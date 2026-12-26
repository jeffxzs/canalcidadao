'use strict';
const main=document.querySelector('main'), home=main.innerHTML;
const cities=['Goianinha','Canguaretama','Natal'];
const departments={'Iluminação':'Serviços Urbanos','Limpeza':'Limpeza Urbana','Pavimentação':'Obras'};
const states=['Recebida','Em análise','Resolvida'];
const initial=()=>cities.map((city,i)=>({city,id:'RN-00'+(i+1),category:Object.keys(departments)[i],location:'Rua de exemplo, '+(i+1),description:['Poste apagado perto da praça','Coleta pendente na calçada','Buraco na pista'][i],step:i,history:states.slice(0,i+1)}));
// Os casos existem somente em memória, até recarregar a página.
let cases=initial();
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const link=(url,label)=>'<a class="botao botao--primario" href="#'+url+'">'+label+'</a>';
const options=arr=>arr.map(v=>'<option>'+v+'</option>').join('');
const button=label=>'<button class="botao botao--primario">'+label+'</button>';
function screen(title,html){
 main.innerHTML='<div class="demo"><a href="#inicio">Voltar ao início</a><h1>'+title+'</h1>'+html+'</div>';
}
function card(c,staff){
 let action='';
 if(staff && c.step<2) action=button(c.step?'Marcar como resolvida':'Iniciar análise');
 if(!staff && c.step===2 && !c.rating) action='<label>Nota do atendimento<select name="nota">'+options([5,4,3,2,1])+'</select></label>'+button('Avaliar')+'<button class="botao" name="reabrir">Reabrir denúncia</button>';
 const history = c.history.map((status, i) => {
   const current = i === c.history.length - 1 ? ' aria-current="step"' : '';
   return '<li' + current + '>' + status + '</li>';
 }).join('');
 return '<form class="cartao" data-case="'+c.id+'"><strong>'+c.id+' · '+states[c.step]+'</strong><h2>'+c.category+' em '+c.city+'</h2><p>Secretaria de '+departments[c.category]+'</p>'+(staff?'<p>'+esc(c.location)+'</p><p>'+esc(c.description)+'</p>':'')+'<h3>Histórico</h3><ol class="historico">'+history+'</ol>'+(c.rating?'<p>Nota registrada · '+c.rating+'/5</p>':'')+action+'</form>';
}
function render(){
 const [route,id]=location.hash.slice(1).split('/');
 const c=cases.find(v=>v.id===id);
 if(route==='registrar'){
 screen('Registrar denúncia anônima','<form class="cartao" id="nova"><p>Escolha o município e a categoria. A descrição e o endereço são fictícios.</p><label>Município<select name="city">'+options(cities)+'</select></label><label>Categoria<select name="category">'+options(Object.keys(departments))+'</select></label><label>Endereço fictício<select name="location">'+options(initial().map(c=>c.location))+'</select></label><p id="descricao" aria-live="polite"></p>'+button('Enviar denúncia de teste')+'</form>');
 updateDescription();
 }else if(route==='recibo'  && c){
 screen('Denúncia de teste registrada','<div class="cartao"><p>Protocolo de demonstração</p><code>'+c.id+'</code><p>Use este código nesta aba para acompanhar o atendimento. O caso só existe nesta simulação.</p>'+link('caso/'+c.id,'Acompanhar pelo protocolo')+link('equipe','Simular atendimento')+'</div>');
 }else if(route==='consultar'){
 screen('Acompanhar pelo protocolo','<form class="cartao" id="consulta"><label>Protocolo<select name="protocolo">'+options(cases.map(c=>c.id))+'</select></label>'+button('Consultar andamento')+'<p role="alert"></p></form>');
 }else if(route==='caso' && c){
 screen('Andamento da denúncia',card(c,false)+link('equipe','Área da equipe'));
 }else if(route==='equipe'){
 screen('Atendimento da equipe','<p>Simule o trabalho da secretaria. As mudanças aparecem no protocolo e nos indicadores desta aba.</p><label>Filtrar por município<select id="cidade">'+options(['Todos',...cities])+'</select></label><section id="fila">'+cases.map(v=>card(v,true)+link('caso/'+v.id,'Ver como cidadão')).join('')+'</section>');
 }else if(route==='indicadores'){
 screen('Transparência por município','<p>Indicadores ilustrativos de '+cases.length+' casos fictícios nesta aba. A simulação usa uma amostra reduzida.</p>'+cities.map(city=>{
 const list=cases.filter(v=>v.city===city),resolved=list.filter(v=>v.step===2).length;
 return '<article class="cartao"><h2>'+city+'</h2><p>'+resolved+' de '+list.length+' resolvidas · '+Math.round(100*resolved/list.length)+'%</p><meter aria-label="Resolução em '+city+'" min="0" max="'+list.length+'" value="'+resolved+'"></meter></article>';
 }).join('')+link('equipe','Simular atendimento'));
 }else main.innerHTML=home;
 window.scrollTo(0,0);main.focus({preventScroll:true});
}
function updateDescription(){
 const category=main.querySelector('[name="category"]').value;
 const example=initial().find(c=>c.category===category);
 main.querySelector('#descricao').textContent='Descrição: '+example.description;
}
main.addEventListener('change',e=>{
 if(e.target.name==='category') updateDescription();
 if(e.target.id==='cidade')document.querySelector('#fila').innerHTML=cases.filter(v=>e.target.value==='Todos'||v.city===e.target.value).map(v=>card(v,true)+link('caso/'+v.id,'Ver como cidadão')).join('');
});
main.addEventListener('submit',e=>{
 e.preventDefault();const f=e.target,data=Object.fromEntries(new FormData(f));
 if(f.id==='nova'){
 const id='RN-'+String(cases.length+1).padStart(3,'0');
 const example=initial().find(c=>c.category===data.category);
 if(!example || !cities.includes(data.city) || !initial().some(c=>c.location===data.location)) return;
 cases.unshift({...example,city:data.city,location:data.location,id,step:0,history:[states[0]]});
 location.hash='recibo/'+id;
 }else if(f.id==='consulta'){
 const found=cases.find(c=>c.id===data.protocolo);
 if(found)location.hash='caso/'+found.id;else f.querySelector('[role=alert]').textContent='Protocolo não encontrado nesta demonstração.';
 }else{
 const c=cases.find(v=>v.id===f.dataset.case);
 if(e.submitter.name==='reabrir'){c.step=1;c.history.push('Reaberta · Em análise');}
 else if(data.nota)c.rating=Number(data.nota);
 else if(c.step<2)c.history.push(states[++c.step]);
 const staff=location.hash==='#equipe';f.outerHTML=card(c,staff);
 const updated=main.querySelector('[data-case="'+c.id+'"]');updated.tabIndex=-1;updated.focus();
 }
});
document.querySelector('#reset').onclick=()=>{if(confirm('Apagar os testes desta aba e voltar aos três exemplos iniciais?')){cases=initial();location.hash='inicio';render();}};
window.addEventListener('hashchange',render);
render();
document.querySelector('.atalho').onclick=e=>{e.preventDefault();main.focus();};
