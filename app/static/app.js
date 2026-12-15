class LojaERP {
  constructor() {
    this.token = localStorage.getItem('uti_token') || '';
    this.prods = []; this.vens = []; this.cats = []; this.ordens = []; this.cart = []; this.soCrit = false;
    this.init();
    if (this.token) this.entrarApp();
  }
  brl(v) { return (+v || 0).toLocaleString('pt-BR', {style:'currency', currency:'BRL'}); }
  async api(url, opt = {}) {
    opt.headers = { ...(opt.headers || {}), 'Authorization': 'Bearer ' + this.token, 'Content-Type': 'application/json' };
    const r = await fetch(url, opt);
    if (r.status === 401) { this.sair(); throw new Error('Sessão expirada'); }
    return r;
  }
  init() {
    document.getElementById('f-login').onsubmit = async (e) => {
      e.preventDefault();
      const r = await fetch('/login', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({usuario:document.getElementById('l-user').value, senha:document.getElementById('l-pass').value}) });
      if (r.ok) { const d = await r.json(); this.token = d.token; localStorage.setItem('uti_token', d.token); this.entrarApp(); }
      else alert('Usuário ou senha inválidos!');
    };
    document.getElementById('f-prod').onsubmit = async (e) => {
      e.preventDefault();
      const id = document.getElementById('p-id').value;
      const body = JSON.stringify({ modelo:document.getElementById('p-mod').value, marca:document.getElementById('p-mar').value, categoria_id:+document.getElementById('p-cat').value, preco_custo:+document.getElementById('p-cus').value, preco:+document.getElementById('p-pre').value, qtd:+document.getElementById('p-qtd').value, minimo:+document.getElementById('p-min').value });
      const r = await this.api(id ? '/produtos/'+id : '/produtos', { method: id?'PUT':'POST', body });
      if (r.ok) { this.fechar('m-prod'); await this.load(); } else alert('Erro ao salvar produto!');
    };
    document.getElementById('f-os').onsubmit = async (e) => {
      e.preventDefault();
      const body = JSON.stringify({ cliente_nome:document.getElementById('os-cli').value, cliente_telefone:document.getElementById('os-tel').value, aparelho:document.getElementById('os-apa').value, senha_aparelho:document.getElementById('os-sen').value, defeito:document.getElementById('os-def').value, valor_servico:+document.getElementById('os-val').value, status:document.getElementById('os-sta').value });
      const r = await this.api('/os', { method:'POST', body });
      if (r.ok) { this.fechar('m-os'); await this.load(); }
    };
  }
  entrarApp() { document.getElementById('login-screen').style.display='none'; document.getElementById('app-screen').style.display='flex'; this.load(); }
  sair() { localStorage.removeItem('uti_token'); this.token=''; document.getElementById('app-screen').style.display='none'; document.getElementById('login-screen').style.display='flex'; }
  aba(id, el) { document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active')); document.querySelectorAll('.nav button').forEach(b=>b.classList.remove('active')); document.getElementById('tab-'+id).classList.add('active'); if(el) el.classList.add('active'); }
  fechar(id) { document.getElementById(id).classList.remove('open'); }
  async load() {
    const [rp, rr, rv, ro] = await Promise.all([this.api('/produtos').then(r=>r.json()), this.api('/relatorio').then(r=>r.json()), this.api('/vendas').then(r=>r.json()), this.api('/os').then(r=>r.json())]);
    this.prods = rp.estoque; this.vens = rv.vendas; this.cats = rr.por_categoria; this.ordens = ro.ordens;
    let vt = 0; this.cats.forEach(c => vt += c.valor_total_estoque);
    document.getElementById('k-fat').innerText = this.brl(rr.faturamento_total);
    document.getElementById('k-luc').innerText = this.brl(rr.lucro_vendas);
    document.getElementById('k-val').innerText = this.brl(vt);
    document.getElementById('k-os').innerText = rr.os_abertas;
    document.getElementById('k-cri').innerText = rr.qtd_criticos;
    this.renderCat(); this.renderSel(); this.renderCart(); this.renderEst(); this.renderVen(); this.renderOS();
  }
  renderCat() {
    const tb = document.getElementById('tb-cat'); tb.innerHTML = '';
    this.cats.forEach(c => { const tr = document.createElement('tr'); tr.innerHTML = '<td><b>'+c.categoria+'</b></td><td>'+c.modelos_cadastrados+'</td><td>'+c.pecas_em_estoque+' un.</td><td>'+this.brl(c.valor_total_estoque)+'</td>'; tb.appendChild(tr); });
  }
  renderSel() {
    const s = document.getElementById('v-prod'); s.innerHTML = '';
    const d = this.prods.filter(p => p.qtd > 0);
    if (!d.length) s.innerHTML = '<option value="">Sem estoque</option>';
    else d.forEach(p => { const o = document.createElement('option'); o.value = p.id; o.textContent = p.marca+' '+p.modelo+' ('+this.brl(p.preco)+' | Disp:'+p.qtd+')'; s.appendChild(o); });
  }
  addCarrinho() {
    const id = +document.getElementById('v-prod').value, qtd = +document.getElementById('v-qtd').value;
    const p = this.prods.find(x => x.id === id); if (!p || qtd <= 0) return;
    const ex = this.cart.find(x => x.produto_id === id);
    if (ex) { if (ex.quantidade + qtd > p.qtd) return alert('Estoque máximo atingido!'); ex.quantidade += qtd; }
    else { if (qtd > p.qtd) return alert('Estoque insuficiente!'); this.cart.push({produto_id:id, nome:p.marca+' '+p.modelo, preco:p.preco, quantidade:qtd}); }
    document.getElementById('v-qtd').value = 1; this.renderCart();
  }
  remCarrinho(idx) { this.cart.splice(idx, 1); this.renderCart(); }
  renderCart() {
    const tb = document.getElementById('tb-cart'); tb.innerHTML = '';
    let sub = 0;
    this.cart.forEach((c, i) => {
      const s = c.preco * c.quantidade; sub += s;
      const tr = document.createElement('tr');
      tr.innerHTML = '<td><b>'+c.nome+'</b></td><td>'+c.quantidade+'x</td><td>'+this.brl(s)+'</td>';
      const td = document.createElement('td'); const b = document.createElement('button'); b.className='btn btn-err btn-sm'; b.textContent='X'; b.onclick=()=>this.remCarrinho(i);
      td.appendChild(b); tr.appendChild(td); tb.appendChild(tr);
    });
    const desc = +document.getElementById('v-desc').value || 0;
    document.getElementById('v-sub-txt').innerText = 'Subtotal: ' + this.brl(sub);
    document.getElementById('v-tot').innerText = this.brl(Math.max(0, sub - desc));
  }
  async finalizarVenda() {
    if (!this.cart.length) return alert('Adicione pelo menos 1 item ao carrinho!');
    const desc = +document.getElementById('v-desc').value || 0, pgto = document.getElementById('v-pgto').value;
    const r = await this.api('/vendas', { method:'POST', body:JSON.stringify({itens:this.cart.map(c=>({produto_id:c.produto_id, quantidade:c.quantidade})), desconto:desc, forma_pagamento:pgto}) });
    if (r.ok) {
      const d = await r.json(); this.cart = []; document.getElementById('v-desc').value = 0; await this.load();
      document.getElementById('rec-txt').innerHTML = d.itens.map(i=>'<div>• '+i.quantidade+'x '+i.nome+' — '+this.brl(i.subtotal)+'</div>').join('') + '<hr style="border-color:#334155;margin:8px 0"><div><b>Pagamento:</b> '+d.forma_pagamento+' | <b>Desconto:</b> '+this.brl(d.desconto)+'</div><div style="font-size:1.15rem;color:#34d399;margin-top:4px;"><b>Total Pago: '+this.brl(d.valor_total)+'</b></div>';
      document.getElementById('m-recibo').classList.add('open');
    } else { const err = await r.json(); alert(err.detail || 'Erro na venda'); }
  }
  renderVen() {
    const tb = document.getElementById('tb-ven'); tb.innerHTML = '';
    this.vens.forEach(v => { const tr = document.createElement('tr'); tr.innerHTML = '<td>#'+v.id+'</td><td><b>'+v.modelo_vendido+'</b></td><td>'+v.quantidade+'</td><td><span class="bdg bdg-ok">'+v.forma_pagamento+'</span></td><td><b>'+this.brl(v.valor_total)+'</b></td><td style="color:#38bdf8">'+this.brl(v.lucro_total)+'</td>'; tb.appendChild(tr); });
  }
  modalOS() { document.getElementById('f-os').reset(); document.getElementById('m-os').classList.add('open'); }
  renderOS() {
    const tb = document.getElementById('tb-os'); tb.innerHTML = '';
    this.ordens.forEach(o => {
      const tr = document.createElement('tr');
      const cor = o.status==='Entregue'?'bdg-ok':(o.status==='Pronto'?'bdg-wrn':'bdg-low');
      tr.innerHTML = '<td>#'+o.id+'</td><td><b>'+o.cliente_nome+'</b><br><small style="color:#94a3b8">'+o.cliente_telefone+'</small></td><td>'+o.aparelho+'</td><td>'+o.defeito+'</td><td>'+(o.senha_aparelho||'-')+'</td><td><b>'+this.brl(o.valor_servico)+'</b></td><td><span class="bdg '+cor+'">'+o.status+'</span></td>';
      const td = document.createElement('td'); td.style.display='flex'; td.style.gap='5px';
      const sel = document.createElement('select'); sel.style.padding='4px'; sel.style.fontSize='0.78rem';
      ['Em Análise','Aguardando Peça','Pronto','Entregue'].forEach(st => { const op = document.createElement('option'); op.value=st; op.textContent=st; if(st===o.status) op.selected=true; sel.appendChild(op); });
      sel.onchange = async () => { await this.api('/os/'+o.id, {method:'PATCH', body:JSON.stringify({status:sel.value})}); await this.load(); };
      const bDel = document.createElement('button'); bDel.className='btn btn-err btn-sm'; bDel.textContent='X'; bDel.onclick = async () => { if(confirm('Excluir OS #'+o.id+'?')) { await this.api('/os/'+o.id,{method:'DELETE'}); await this.load(); } };
      td.append(sel, bDel); tr.appendChild(td); tb.appendChild(tr);
    });
  }
  toggleCrit() { this.soCrit = !this.soCrit; document.getElementById('b-crit').classList.toggle('active', this.soCrit); this.renderEst(); }
  renderEst() {
    const q = document.getElementById('busca').value.toLowerCase(), tb = document.getElementById('tb-est'); tb.innerHTML = '';
    this.prods.filter(p => (p.modelo.toLowerCase().includes(q)||p.marca.toLowerCase().includes(q)) && (!this.soCrit || p.qtd < p.minimo)).forEach(p => {
      const cr = p.qtd < p.minimo, tr = document.createElement('tr');
      tr.innerHTML = '<td>#'+p.id+'</td><td><b>'+p.modelo+'</b></td><td>'+p.marca+'</td><td>'+p.categoria+'</td><td style="color:#94a3b8">'+this.brl(p.preco_custo)+'</td><td><b>'+this.brl(p.preco)+'</b></td><td><b>'+p.qtd+'</b> <small>(mín:'+p.minimo+')</small></td><td><span class="bdg '+(cr?'bdg-low':'bdg-ok')+'">'+(cr?'Repor':'OK')+'</span></td>';
      const td = document.createElement('td'); td.style.display='flex'; td.style.gap='5px';
      const b1 = document.createElement('button'); b1.className='btn btn-sm'; b1.textContent='+1'; b1.onclick=async()=>{ await this.api('/repor',{method:'POST',body:JSON.stringify({produto_id:p.id,quantidade:1})}); await this.load(); };
      const b2 = document.createElement('button'); b2.className='btn btn-wrn btn-sm'; b2.textContent='Editar'; b2.onclick=()=>this.modalEdit(p.id);
      const b3 = document.createElement('button'); b3.className='btn btn-err btn-sm'; b3.textContent='X'; b3.onclick=async()=>{ if(confirm('Excluir?')) { await this.api('/produtos/'+p.id,{method:'DELETE'}); await this.load(); } };
      td.append(b1, b2, b3); tr.appendChild(td); tb.appendChild(tr);
    });
  }
  modalNovo() { document.getElementById('m-tit').innerText='➕ Novo Produto'; document.getElementById('f-prod').reset(); document.getElementById('p-id').value=''; document.getElementById('p-cus').value=0; document.getElementById('p-min').value=3; document.getElementById('m-prod').classList.add('open'); }
  modalEdit(id) {
    const p = this.prods.find(x=>x.id===id); if(!p) return;
    document.getElementById('m-tit').innerText='✏️ Editar #'+p.id; document.getElementById('p-id').value=p.id;
    document.getElementById('p-mod').value=p.modelo; document.getElementById('p-mar').value=p.marca; document.getElementById('p-cat').value=p.categoria_id;
    document.getElementById('p-cus').value=p.preco_custo; document.getElementById('p-pre').value=p.preco; document.getElementById('p-qtd').value=p.qtd; document.getElementById('p-min').value=p.minimo;
    document.getElementById('m-prod').classList.add('open');
  }
  csv() {
    const l = ["ID;Modelo;Marca;Categoria;Custo;Preco;Qtd;Minimo", ...this.prods.map(p=>[p.id,p.modelo,p.marca,p.categoria,p.preco_custo,p.preco,p.qtd,p.minimo].join(";"))];
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(["\uFEFF"+l.join("\n")],{type:'text/csv'})); a.download='uti_celular_erp.csv'; a.click();
  }
}
const ui = new LojaERP();
