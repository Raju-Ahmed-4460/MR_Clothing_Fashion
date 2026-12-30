/* AUVRIVA — main render router and startup */
function render(){document.body.className=role==='admin'?'dark':'';$('#app').innerHTML=demoBar()+((role==='public'||role==='customer'&&page==='Shop')?storefront():shell(role==='customer'?customer():role==='admin'?adminDashboard():managerDashboard()));renderProducts();renderOrderRows();initTryOnUI()}
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeModal()});$('#modal').addEventListener('click',e=>{if(e.target===$('#modal'))closeModal()});render();
