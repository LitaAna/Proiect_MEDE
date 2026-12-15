(function(root){
  'use strict';
  const P=['Noapte · 00–06','Dimineață · 06–12','Prânz · 12–18','Seară · 18–24'];
  const S=['Primăvară','Vară','Toamnă','Iarnă'];
  function defaults(d){return {start:d.meta.start,end:d.meta.end,station:'all',source:'Combinate',method:'UMAP',group:'all',season:'all',period:'all',anomalyOnly:false};}
  function key(s){return s.source+':'+s.method;}
  function select(d,s){
    if(!s.start||!s.end||s.start>s.end)return [];
    const m=d.models[key(s)]; if(!m)return [];
    return d.rows.reduce((a,r,i)=>{if(r[0]>=s.start&&r[0]<=s.end&&
      (s.station==='all'||d.meta.stations[r[1]]===s.station)&&
      (s.group==='all'||m.groups[i]===Number(s.group))&&
      (s.season==='all'||r[3]===Number(s.season))&&
      (s.period==='all'||r[2]===Number(s.period))&&(!s.anomalyOnly||m.outliers[i]===1))a.push(i);return a;},[]);
  }
  function mean(a){return a.length?a.reduce((s,n)=>s+n,0)/a.length:null;}
  function median(a){if(!a.length)return null;const b=[...a].sort((a,b)=>a-b),j=Math.floor(b.length/2);return b.length%2?b[j]:(b[j-1]+b[j])/2;}
  function stats(d,ids,m){const p=ids.map(i=>d.rows[i][4]);return {n:ids.length,mean:mean(p),median:median(p),outliers:ids.reduce((n,i)=>n+m.outliers[i],0),days:new Set(ids.map(i=>d.rows[i][0])).size};}
  function aggregate(d,ids,column,kind){
    const map=new Map();for(const i of ids){const r=d.rows[i],k=r[column];if(!map.has(k))map.set(k,[]);map.get(k).push(r[4]);}
    let keys=kind==='station'?d.meta.stations.map((_,i)=>i):kind==='season'?[0,1,2,3]:kind==='period'?[0,1,2,3]:[...map.keys()].sort();
    return keys.map(k=>({key:k,label:kind==='station'?d.meta.stations[k]:kind==='season'?S[k]:kind==='period'?P[k]:k,n:(map.get(k)||[]).length,value:mean(map.get(k)||[])}));
  }
  function profiles(d,ids,m){return Array.from({length:m.k},(_,g)=>{const a=ids.filter(i=>m.groups[i]===g+1);return {group:g+1,n:a.length,pm:mean(a.map(i=>d.rows[i][4])),temp:mean(a.map(i=>d.rows[i][5])),wind:mean(a.map(i=>d.rows[i][6]))};});}
  function csv(d,ids,s){const m=d.models[key(s)];const rows=[['Data','Statie','Interval 6h','Anotimp','PM2.5 (µg/m³)','Temperatura (°C)','Vant (km/h)','Sursa grupare','Metoda','Grup','Observatie neobisnuita']];for(const i of ids){const r=d.rows[i];rows.push([r[0],d.meta.stations[r[1]],P[r[2]],S[r[3]],r[4],r[5],r[6],s.source,s.method,'G'+m.groups[i],m.outliers[i]?'Da':'Nu']);}return '\ufeff'+rows.map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n');}
  const api={defaults,key,select,mean,median,stats,aggregate,profiles,csv,periodNames:P,seasonNames:S};root.CP5Core=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof window!=='undefined'?window:globalThis);
