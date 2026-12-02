// The same JSON is consumed by Chart.js for preview and python-pptx for export.
// Types: column, bar, line, stacked-column, stacked-bar, percent-column, percent-bar, doughnut, combo, area, stacked-area.
// combo: series with "as":"line" are lines, on a right-hand axis when one says "axis":"right".
// Canvas text does not wait for a web font nobody has asked for yet: load the chart fonts, then draw.
const pptkitChartFonts=[...new Set([...document.querySelectorAll('[data-pptx="chart"]')].map(el=>{
  try{return JSON.parse(document.getElementById(el.dataset.source).textContent).font||'Pretendard'}catch(e){return 'Pretendard'}}))];
// waterfall -> stacked columns: invisible base, rises, falls, totals (same rule as html_deck._waterfall).
const pptkitWaterfall=spec=>{
  const values=spec.series[0].values, totals=new Set(spec.totals||[0,values.length-1]), sign=spec.negativeSign||'-';
  const base=[],up=[],down=[],total=[];let running=0;
  values.forEach((v,i)=>{
    if(totals.has(i)){const t=v==null?running:v;base.push(0);up.push(0);down.push(0);total.push(t);running=t;}
    else{base.push(running+Math.min(v,0));up.push(Math.max(v,0));down.push(Math.max(-v,0));total.push(0);running+=v;}});
  const c={up:'#1E8E5A',down:'#D64545',total:'#1F3A68',...(spec.colors&&!Array.isArray(spec.colors)?spec.colors:{})};
  const f=spec.numberFormat||'#,##0';
  return {...spec,type:'stacked-column',colors:null,waterfall:true,series:[
    {name:'_base',values:base,role:'base'},{name:'증가',values:up,color:c.up,labelFormat:`"+"${f};;`},
    {name:'감소',values:down,color:c.down,labelFormat:`"${sign}"${f};;`},
    {name:spec.series[0].name||'합계',values:total,color:c.total,labelFormat:`${f};;`}]};
};
// The first section of an Excel number format: "prefix"#,##0.0"suffix" (zeros are hidden by the ;; sections).
const pptkitFormat=code=>{const first=code.split(';')[0], pre=(first.match(/^"([^"]*)"/)||[,''])[1],
  post=(first.match(/"([^"]*)"$/)||[,''])[1], d=((first.match(/0\.(0+)/)||[,''])[1]).length, comma=first.includes(',');
  return v=>pre+(comma?v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}):v.toFixed(d))+(post!==pre||!pre?post:'');};
window.pptkitReady=Promise.all(pptkitChartFonts.flatMap(f=>[`16px "${f}"`,`700 16px "${f}"`].map(q=>document.fonts.load(q).catch(()=>[]))))
  .then(()=>document.fonts.ready).then(()=>{
  const palette=['#315EF5','#F28C28','#13A89E','#8E5CD9','#C9CED6'];
  for(const el of document.querySelectorAll('[data-pptx="chart"]')){
    let spec=JSON.parse(document.getElementById(el.dataset.source).textContent);
    if(spec.type==='waterfall')spec=pptkitWaterfall(spec);
    const canvas=document.createElement('canvas');el.appendChild(canvas);
    const type=spec.type, line=type==='line', donut=type==='doughnut', combo=type==='combo', area=type.endsWith('area');
    const asLine=s=>combo&&(s.as==='line'||s.line===true), right=combo&&spec.series.some(s=>asLine(s)&&(s.axis==='right'||s.axis==='secondary'));
    const horizontal=type.endsWith('bar'), stacked=/^(stacked|percent)/.test(type), percent=type.startsWith('percent');
    const colors=(spec.colors||palette).map(c=>c.startsWith('#')?c:'#'+c);
    const hex=c=>c&&!String(c).startsWith('#')?'#'+c:c;
    const totals=spec.categories.map((_,i)=>spec.series.reduce((t,s)=>t+s.values[i],0)||1);
    const ticks={font:{family:spec.font||'Pretendard',size:spec.fontSize||16},color:spec.labelColor||'#61716B',padding:10};
    // Value labels drawn the way the PowerPoint export places them, so the HTML review shows what the deck shows.
    const fmtCode=spec.labelFormat||(percent?'0"%"':spec.numberFormat||'#,##0');
    const decimals=((fmtCode.match(/0\.(0+)/)||[,''])[1]).length;
    const suffix=(fmtCode.match(/"([^"]*)"$/)||[,''])[1]+(spec.valueSuffix||'');
    const format=(code,extra='')=>{const d=((code.match(/0\.(0+)/)||[,''])[1]).length, tail=(code.match(/"([^"]*)"$/)||[,''])[1]+extra;
      return v=>(code.includes(',')?v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}):v.toFixed(d))+tail;};
    const fmt=format(fmtCode,spec.valueSuffix||'');
    const lineSpec=spec.series.find(s=>asLine(s)&&(s.labelFormat||s.numberFormat));
    const lineFmt=lineSpec?format(lineSpec.labelFormat||lineSpec.numberFormat):fmt, axisFmt=lineSpec&&lineSpec.numberFormat?format(lineSpec.numberFormat):format('#,##0.0');
    const inkOn=c=>{const h=String(c).replace('#','');const [r,g,b]=[0,2,4].map(k=>parseInt(h.slice(k,k+2),16)/255);
      return 0.2126*r+0.7152*g+0.0722*b<0.6?'#FFFFFF':'#1F2933'};
    const valueLabels={id:'pptkitValues',afterDatasetsDraw(chart){
      if(spec.showValues===false||(area&&spec.showValues!==true))return;
      const g=chart.ctx;g.save();g.font=`${ticks.font.size}px ${ticks.font.family}`;
      chart.data.datasets.forEach((ds,di)=>chart.getDatasetMeta(di).data.forEach((el,i)=>{
        const v=ds.data[i];if(v==null||ds.pptkitSkip||(ds.pptkitFmt&&!v))return;
        const fill=Array.isArray(ds.backgroundColor)?ds.backgroundColor[i]:ds.backgroundColor;
        const lined=line||ds.type==='line';
        let x=el.x,y=el.y,text=(ds.pptkitFmt||(ds.type==='line'&&combo?lineFmt:fmt))(v),color=ticks.color;g.textAlign='center';g.textBaseline='middle';
        if(donut){const total=ds.data.reduce((a,b)=>a+b,0)||1;const p=el.tooltipPosition();x=p.x;y=p.y;
          text=spec.showPercent===false?fmt(v):Math.round(v/total*100)+'%';color=inkOn(fill);}
        else if(stacked){x=horizontal?(el.x+el.base)/2:el.x;y=horizontal?el.y:(el.y+el.base)/2;color=inkOn(fill);
          if(Math.abs(horizontal?el.x-el.base:el.y-el.base)<ticks.font.size*1.2)return;}
        else if(lined){y=el.y-ticks.font.size;}
        else if(horizontal){x=el.x+8;g.textAlign='left';}
        else{y=el.y-ticks.font.size*0.8;}
        if(combo&&ds.type==='line'){const w=g.measureText(text).width+8,h=ticks.font.size+4;  // the line crosses the bars
          g.fillStyle=hex(spec.surface)||'#FFFFFF';g.fillRect(x-w/2,y-h/2,w,h);}
        g.fillStyle=color;g.fillText(text,x,y);
      }));g.restore();}};
    const valueScale={beginAtZero:true,stacked,max:percent?100:spec.maxValue,ticks:{...ticks,stepSize:percent?25:spec.majorUnit,
      callback:percent?(v=>v+'%'):undefined},
      afterBuildTicks:axis=>{if(spec.majorUnit&&!percent)axis.ticks=axis.ticks.filter(t=>Math.abs(t.value/spec.majorUnit-Math.round(t.value/spec.majorUnit))<1e-8)}};
    const legend={display:(donut||spec.series.length>1)&&!spec.waterfall,position:spec.legend||'bottom',
      labels:{color:ticks.color,font:ticks.font,usePointStyle:true,boxWidth:8,padding:20,
        sort:(a,b)=>a.datasetIndex-b.datasetIndex}};  // the series order, as in PowerPoint (draw order aside)
    if(donut){
      const s=spec.series[0];
      new Chart(canvas,{type:'doughnut',data:{labels:spec.categories,datasets:[{data:s.values,
        backgroundColor:(s.colors||colors).map(hex),borderColor:hex(spec.surface)||'#FFFFFF',borderWidth:2}]},
        options:{animation:false,responsive:true,maintainAspectRatio:false,cutout:(spec.hole||60)+'%',
          plugins:{legend,tooltip:{enabled:false}}},plugins:[valueLabels]});
      continue;
    }
    new Chart(canvas,{type:line||area?'line':'bar',data:{labels:spec.categories,datasets:spec.series.map((s,k)=>{
      const color=hex(s.color)||colors[k%colors.length];
      if(asLine(s))return {type:'line',label:s.name,data:s.values,yAxisID:right?'y1':'y',borderColor:color,backgroundColor:color,borderWidth:3,
        pointRadius:4.5,pointBackgroundColor:color,pointBorderColor:'#FFFFFF',pointBorderWidth:1.5,tension:0,order:0};  // Chart.js draws higher orders first: lines over bars
      if(area)return {label:s.name,data:s.values,borderColor:color,backgroundColor:color,borderWidth:0,pointRadius:0,
        fill:stacked?(k?'-1':'origin'):'origin',tension:0,order:1};
      return {label:s.name,data:percent?s.values.map((v,i)=>v/totals[i]*100):s.values,
        pptkitSkip:s.role==='base',pptkitFmt:s.labelFormat?pptkitFormat(s.labelFormat):null,
        backgroundColor:s.role==='base'?'rgba(0,0,0,0)':s.colors?s.colors.map(hex):color,borderColor:color,borderWidth:line?3:0,
        pointRadius:0,pointHoverRadius:0,tension:0,borderRadius:0,barPercentage:stacked?.75:.65,categoryPercentage:.8,order:1};
    })},options:{animation:false,responsive:true,maintainAspectRatio:false,indexAxis:horizontal?'y':'x',
      plugins:{legend,tooltip:{enabled:false}},
      layout:{padding:{top:spec.showValues===false?10:28,right:horizontal?56:16}},
      scales:{x:{ticks,stacked,offset:!horizontal,grid:{display:horizontal,color:spec.gridColor||'#DBE3DD',drawTicks:false},border:{display:false},
        ...(horizontal?valueScale:{})},
      y:{ticks,stacked,grid:{display:!horizontal,color:spec.gridColor||'#DBE3DD',drawTicks:false},border:{display:false},
        ...(!horizontal?valueScale:{})},
      ...(right?{y1:{position:'right',beginAtZero:true,grid:{display:false,drawTicks:false},border:{display:false},
        ticks:{...ticks,callback:v=>axisFmt(v)}}}:{})}
    },plugins:[valueLabels]});
  }
});
