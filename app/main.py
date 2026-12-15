import os, secrets
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from models import LoginSchema, ProdutoSchema, VendaCarrinhoSchema, OrdemServicoSchema
from repository import EstoqueRepository

NOME_LOJA = os.getenv("NOME_LOJA", "UTI CELULAR")
ADMIN_USER = os.getenv("ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("ADMIN_PASS", "uti2026")
DB_PATH = os.getenv("DB_PATH", "/app/dados/loja_celular.db")

app = FastAPI(title=f"{NOME_LOJA} • ERP", version="5.0.0")
app.mount("/static", StaticFiles(directory="/app/static"), name="static")
repo = EstoqueRepository(DB_PATH)
SESSOES = set()

def auth(authorization: str = Header(default="")):
    if authorization.replace("Bearer ", "") not in SESSOES:
        raise HTTPException(status_code=401, detail="Não autorizado")

@app.get("/")
def home():
    return FileResponse("/app/static/index.html")

@app.post("/login")
def login(d: LoginSchema):
    if d.usuario == ADMIN_USER and d.senha == ADMIN_PASS:
        t = secrets.token_hex(24)
        SESSOES.add(t)
        return {"token": t}
    raise HTTPException(status_code=401, detail="Login inválido")

@app.post("/produtos", status_code=201)
def add_prod(item: ProdutoSchema, authorization: str = Header(default="")):
    auth(authorization)
    return {"id": repo.cadastrar(item)}

@app.get("/produtos")
def get_prods(authorization: str = Header(default="")):
    auth(authorization)
    return {"estoque": repo.listar_todos()}

@app.put("/produtos/{pid}")
def edit_prod(pid: int, item: ProdutoSchema, authorization: str = Header(default="")):
    auth(authorization)
    if not repo.editar(pid, item): raise HTTPException(404)
    return {"status": "ok"}

@app.delete("/produtos/{pid}")
def del_prod(pid: int, authorization: str = Header(default="")):
    auth(authorization)
    if not repo.excluir(pid): raise HTTPException(404)
    return {"status": "ok"}

class ReporIn(BaseModel):
    produto_id: int
    quantidade: int = 1

@app.post("/repor")
def repor(m: ReporIn, authorization: str = Header(default="")):
    auth(authorization)
    if not repo.repor_estoque(m.produto_id, m.quantidade): raise HTTPException(404)
    return {"status": "ok"}

@app.post("/vendas")
def vender(v: VendaCarrinhoSchema, authorization: str = Header(default="")):
    auth(authorization)
    try: return repo.registrar_venda_carrinho(v)
    except ValueError as e: raise HTTPException(404, str(e))
    except PermissionError as e: raise HTTPException(400, str(e))

@app.get("/vendas")
def get_vendas(authorization: str = Header(default="")):
    auth(authorization)
    return {"vendas": repo.listar_vendas()}

@app.post("/os", status_code=201)
def add_os(o: OrdemServicoSchema, authorization: str = Header(default="")):
    auth(authorization)
    return {"id": repo.criar_os(o)}

@app.get("/os")
def get_os(authorization: str = Header(default="")):
    auth(authorization)
    return {"ordens": repo.listar_os()}

class StatusOSIn(BaseModel):
    status: str

@app.patch("/os/{oid}")
def set_os(oid: int, d: StatusOSIn, authorization: str = Header(default="")):
    auth(authorization)
    if not repo.atualizar_status_os(oid, d.status): raise HTTPException(404)
    return {"status": "ok"}

@app.delete("/os/{oid}")
def del_os(oid: int, authorization: str = Header(default="")):
    auth(authorization)
    if not repo.excluir_os(oid): raise HTTPException(404)
    return {"status": "ok"}

@app.get("/relatorio")
def relatorio(authorization: str = Header(default="")):
    auth(authorization)
    return repo.gerar_relatorio()
