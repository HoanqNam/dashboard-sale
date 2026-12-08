/* dash-lite: bản chạy tĩnh của khung "dash" mà dashboard trong Claude dùng.
   Dữ liệu lấy từ data.json (đã ẩn SĐT), không gọi Google Sheet. */
(function(){
  const loaders={}, calcs={}, draws={}, srcRaw={}, hooks=[];
  let params={}, memo={}, started=false, linkName='ngay';
  const colors=['#2563eb','#16a34a','#d97706','#9333ea','#dc2626','#0891b2'];

  function evalSource(name){
    if(memo[name]!==undefined) return memo[name];
    let res;
    try{
      if(calcs[name]){
        const c=calcs[name];
        const ins=c.inputs.map(n=>{const r=evalSource(n);if(r.status!=='ok')throw new Error('input '+n);return r.data});
        res={status:'ok',data:c.fn.apply(null,ins)};
      }else if(loaders[name]&&srcRaw[name]!==undefined){
        const out=loaders[name].fn({answer:srcRaw[name]});
        res={status:'ok',data:out&&out.rows?out.rows:out};
      }else{
        res={status:srcRaw[name]===undefined?'loading':'error',data:null};
      }
    }catch(e){
      console.error('dash-lite:',name,e);
      res={status:'error',data:null};
    }
    memo[name]=res;return res;
  }

  function drawAll(){
    Object.keys(draws).forEach(t=>{
      document.querySelectorAll('[data-draw="'+t+'"]').forEach(el=>{
        try{draws[t](el)}catch(e){console.error('draw',t,e)}
      });
    });
  }

  function refresh(){
    if(!started)return;
    for(let i=0;i<6;i++){
      memo={};
      const before=JSON.stringify(params);
      drawAll();
      hooks.forEach(h=>{try{h()}catch(e){console.error('onData',e)}});
      if(JSON.stringify(params)===before)break;
    }
  }

  window.dash={
    colors:colors,
    loader:function(name,def){loaders[name]=def},
    calc:function(name,def){calcs[name]=def},
    draw:function(type,fn){draws[type]=fn},
    data:function(name){return evalSource(name)},
    params:function(){return Object.assign({},params)},
    setParams:function(p){Object.keys(p).forEach(k=>{if(p[k]===''||p[k]==null)delete params[k];else params[k]=p[k]});refresh()},
    onData:function(fn){hooks.push(fn)},
    setLink:function(name){linkName=name;try{history.replaceState(null,'','#'+name)}catch(e){}},
    init:function(data){
      srcRaw.chat=data.chat;srcRaw.chat0=data.chat;
      srcRaw.phan_tich=data.phan_tich;srcRaw.danh_gia=data.danh_gia;srcRaw.tabs=data.tabs;
      srcRaw.bao_cao=data.bao_cao||{values:[]};srcRaw.bo_qua=data.bo_qua||{values:[]};srcRaw.doi_sale=data.doi_sale||{values:[]};srcRaw.nhan_su=data.nhan_su||{values:[]};
    },
    start:function(){started=true;refresh();window.addEventListener('resize',function(){drawAll()})}
  };
})();
