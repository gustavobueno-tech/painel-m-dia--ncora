(function(){
  const RAW=window.__BI_DATA__;const DEF={inicio:'2026-09-01',fim:'2026-12-04',plataformas:['Google','Meta','TikTok'],marca:''};
  let params=JSON.parse(JSON.stringify(DEF));const calcs={},cache={},draws=[],onDatas=[];let ver=0;
  function data(id){
    if(RAW[id])return{status:'ok',data:RAW[id]};
    const c=calcs[id];if(!c)return{status:'missing',data:[]};
    if(!cache[id]||cache[id].v!==ver){const args=c.inputs.map(i=>data(i).data);cache[id]={v:ver,d:c.fn(...args)};}
    return{status:'ok',data:cache[id].d};
  }
  const css=getComputedStyle(document.documentElement);
  window.dash={data,calc:(id,o)=>{calcs[id]=o;},params:()=>params,
    setParams:o=>{params=Object.assign({},params,o);ver++;render();},
    resetParams:()=>{params=JSON.parse(JSON.stringify(DEF));ver++;render();},
    onData:fn=>{onDatas.push(fn);},draw:(name,f)=>{if(typeof f==='undefined'){runDraw(name);return;}draws.push({name,f});},
    colors:['#00a096','#00273c','#8faebf','#b8790a'],setLink:()=>{}};
  const mounted=new WeakMap();
  function runOne(d,el){if(typeof d.f==='function'){d.f(el);return;}let m=mounted.get(el);if(!m){el.replaceChildren();m={made:d.f.mount?d.f.mount(el):undefined};mounted.set(el,m);}d.f.update&&d.f.update(el,m.made);}
  function runDraw(name){draws.filter(d=>d.name===name).forEach(d=>document.querySelectorAll('[data-draw="'+name+'"]').forEach(el=>{try{runOne(d,el);}catch(e){console.error(name,e);}}));}
  function render(){onDatas.forEach(f=>{try{f();}catch(e){console.error(e);}});draws.forEach(d=>document.querySelectorAll('[data-draw="'+d.name+'"]').forEach(el=>{try{runOne(d,el);}catch(e){console.error(d.name,e);}}));}
  window.__BI_RENDER__=render;let t;window.addEventListener('resize',()=>{clearTimeout(t);t=setTimeout(render,150);});
})();
