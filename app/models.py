from pydantic import BaseModel, Field

class LoginSchema(BaseModel):
    usuario: str
    senha: str

class ProdutoSchema(BaseModel):
    modelo: str = Field(min_length=2)
    marca: str = Field(min_length=2)
    preco_custo: float = Field(default=0.0, ge=0)
    preco: float = Field(gt=0)
    qtd: int = Field(ge=0)
    minimo: int = Field(default=3, ge=1)
    categoria_id: int = Field(ge=1, le=5)

class ItemCarrinho(BaseModel):
    produto_id: int = Field(ge=1)
    quantidade: int = Field(gt=0)

class VendaCarrinhoSchema(BaseModel):
    itens: list[ItemCarrinho] = Field(min_length=1)
    desconto: float = Field(default=0.0, ge=0)
    forma_pagamento: str = Field(default="PIX")

class OrdemServicoSchema(BaseModel):
    cliente_nome: str = Field(min_length=2)
    cliente_telefone: str = Field(default="")
    aparelho: str = Field(min_length=2)
    senha_aparelho: str = Field(default="")
    defeito: str = Field(min_length=2)
    valor_servico: float = Field(default=0.0, ge=0)
    status: str = Field(default="Em Análise")
