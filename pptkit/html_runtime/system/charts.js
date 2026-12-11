// The same JSON is consumed by Chart.js for preview and python-pptx for export.
// Types: column, bar, line, stacked-column, stacked-bar, percent-column, percent-bar, doughnut, pie, combo, area, stacked-area,
// waterfall, scatter, bubble (points [x,y] / [x,y,size], "labels", "cross":[x,y]), radar (categories are the spokes).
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
// scatter / bubble: the axes, labels beside the points, and (with "cross") the two axes through one point, as the
// PowerPoint export draws them. A bubble's area follows its size; the largest is a quarter of the plot's short side.
// The axis bounds and step of html_deck._nice: 4 to 6 round steps, from 0 when the data sit well above it.
const pptkitNice=(lo,hi,pad)=>{if(lo>=0&&lo<0.4*hi)lo=0;const span=(hi-lo)||Math.abs(hi)||1;
  let step=10**Math.floor(Math.log10(span/5));for(const m of [1,2,2.5,5,10]){if(span/(step*m)<=6){step*=m;break;}}
  let low=Math.floor(lo/step)*step,high=Math.ceil(hi/step)*step;
  if(pad){low=(lo!==0||low<0)?low-step:low;high+=step;}if(high===low)high=low+step;
  return [Math.round(low*1e10)/1e10,Math.round(high*1e10)/1e10,step];};
const pptkitXY=(canvas,spec,colors,hex,ticks,format)=>{
  const bubble=spec.type==='bubble', cross=spec.cross;
  const biggest=Math.max(1e-9,...spec.series.flatMap(s=>s.points.map(p=>p[2]||0)));
  const box=canvas.parentElement.getBoundingClientRect(), side=Math.max(60,Math.min(box.width-90,box.height-110));
  const bound=k=>{const v=spec.series.flatMap(s=>s.points.map(p=>p[k])).concat(cross?[cross[k]]:[]);
    const [lo,hi,step]=pptkitNice(Math.min(...v),Math.max(...v),bubble);const n='xy'[k];
    const d=step<1?Math.max(0,-Math.floor(Math.log10(step)+1e-9)):0;
    return {min:spec[n+'Min']??lo,max:spec[n+'Max']??hi,step:spec[n+'Step']??step,code:spec[n+'Format']||('#,##0'+(d?'.'+'0'.repeat(d):''))};};
  const bx=bound(0),by=bound(1);
  const alpha=(c,a)=>{const h=String(c).replace('#','');return `rgba(${[0,2,4].map(k=>parseInt(h.slice(k,k+2),16)).join(',')},${a})`;};
  const datasets=spec.series.map((s,k)=>{const c=hex(s.color)||colors[k%colors.length];
    return {label:s.name,pptkitLabels:s.labels||[],
      data:s.points.map(p=>({x:p[0],y:p[1],r:bubble?Math.sqrt((p[2]||0)/biggest)*side*0.125*(spec.bubbleScale||100)/100:undefined})),
      backgroundColor:bubble?alpha(c,spec.bubbleOpacity??0.75):c,borderColor:hex(spec.surface)||'#FFFFFF',borderWidth:bubble?1:1.5,
      pointRadius:(spec.markerSize||10)*0.67,pointHoverRadius:(spec.markerSize||10)*0.67};});
  const axis=(b,label,grid)=>({type:'linear',min:b.min,max:b.max,
    ticks:{...ticks,stepSize:b.step,callback:v=>format(b.code)(v)},grid:{display:grid,color:spec.gridColor||'#DBE3DD',drawTicks:false},
    border:{display:false},title:{display:!!label,text:label,color:ticks.color,font:ticks.font}});
  const labels={id:'pptkitPointLabels',afterDatasetsDraw(chart){const g=chart.ctx;g.save();
    g.font=`${ticks.font.size}px ${ticks.font.family}`;g.fillStyle=ticks.color;g.textBaseline='middle';
    chart.data.datasets.forEach((ds,di)=>chart.getDatasetMeta(di).data.forEach((el,i)=>{const t=ds.pptkitLabels[i];if(!t)return;
      const r=el.options.radius||6;
      if(bubble&&spec.labelsInside){g.textAlign='center';g.fillText(t,el.x,el.y);}else{g.textAlign='left';g.fillText(t,el.x+r+6,el.y);}}));
    g.restore();}};
  const quad={id:'pptkitCross',beforeDatasetsDraw(chart){if(!cross)return;const g=chart.ctx,a=chart.chartArea;
    const x=chart.scales.x.getPixelForValue(cross[0]),y=chart.scales.y.getPixelForValue(cross[1]);
    g.save();g.strokeStyle=hex(spec.crossColor)||'#9AA5B1';g.lineWidth=1.33;g.beginPath();
    g.moveTo(x,a.top);g.lineTo(x,a.bottom);g.moveTo(a.left,y);g.lineTo(a.right,y);g.stroke();g.restore();}};
  new Chart(canvas,{type:bubble?'bubble':'scatter',data:{datasets},options:{animation:false,responsive:true,maintainAspectRatio:false,
    plugins:{legend:{display:spec.series.length>1,position:spec.legend||'bottom',labels:{color:ticks.color,font:ticks.font,usePointStyle:true,boxWidth:8,padding:20}},
      tooltip:{enabled:false}},layout:{padding:{top:16,right:24}},
    scales:{x:axis(bx,spec.xLabel,false),y:axis(by,spec.yLabel,!cross)}},
    plugins:[labels,quad]});
};
// radar: the spokes are the categories; lines with points, or shaded areas with "fill".
const pptkitRadar=(canvas,spec,colors,hex,ticks)=>{
  const alpha=(c,a)=>{const h=String(c).replace('#','');return `rgba(${[0,2,4].map(k=>parseInt(h.slice(k,k+2),16)).join(',')},${a})`;};
  new Chart(canvas,{type:'radar',data:{labels:spec.categories,datasets:spec.series.map((s,k)=>{const c=hex(s.color)||colors[k%colors.length];
    return {label:s.name,data:s.values,borderColor:c,borderWidth:3,backgroundColor:spec.fill?alpha(c,spec.fillOpacity??0.22):'rgba(0,0,0,0)',
      fill:!!spec.fill,pointRadius:spec.fill?0:4,pointBackgroundColor:c,pointBorderColor:hex(spec.surface)||'#FFFFFF'};})},
    options:{animation:false,responsive:true,maintainAspectRatio:false,
      plugins:{legend:{display:spec.series.length>1,position:spec.legend||'bottom',labels:{color:ticks.color,font:ticks.font,usePointStyle:true,boxWidth:8,padding:20}},
        tooltip:{enabled:false}},
      scales:{r:{min:spec.minValue??0,max:spec.maxValue,ticks:{...ticks,stepSize:spec.majorUnit,backdropColor:'rgba(0,0,0,0)'},
        pointLabels:{color:ticks.color,font:ticks.font},grid:{color:spec.gridColor||'#DBE3DD'},angleLines:{color:spec.gridColor||'#DBE3DD'}}}}});
};
window.pptkitReady=Promise.all(pptkitChartFonts.flatMap(f=>[`16px "${f}"`,`700 16px "${f}"`].map(q=>document.fonts.load(q).catch(()=>[]))))
  .then(()=>document.fonts.ready).then(()=>{
  const palette=['#315EF5','#F28C28','#13A89E','#8E5CD9','#C9CED6'];
  for(const el of document.querySelectorAll('[data-pptx="chart"]')){
    let spec=JSON.parse(document.getElementById(el.dataset.source).textContent);
    if(spec.type==='waterfall')spec=pptkitWaterfall(spec);
    if(spec.highlight!=null&&['column','bar','combo'].includes(spec.type)){  // html_deck: the other bars a pale tint
      const hl=[].concat(spec.highlight).map(String), base=(spec.colors||palette).map(c=>c.startsWith('#')?c:'#'+c);
      const tint=(c,t)=>'#'+[1,3,5].map(i=>Math.round(parseInt(c.slice(i,i+2),16)*(1-t)+255*t).toString(16).padStart(2,'0')).join('');
      spec={...spec,series:spec.series.map((s,k)=>{if(s.colors||s.as==='line'||s.line===true)return s;
        const c=(s.color?(String(s.color).startsWith('#')?String(s.color):'#'+s.color):base[k%base.length]);
        return {...s,colors:spec.categories.map(x=>hl.includes(String(x))?c:tint(c,0.62))};})};}
    if(spec.target!=null&&['column','line','combo'].includes(spec.type)){  // the dashed goal line of html_deck._target
      const t=typeof spec.target==='object'?spec.target:{value:spec.target};
      spec={...spec,type:spec.type==='column'?'combo':spec.type,series:[...spec.series,{name:t.label||('목표 '+t.value.toLocaleString('en-US')),
        values:spec.categories.map(()=>t.value),as:'line',role:'target',color:t.color||'#5B6573'}]};}
    const canvas=document.createElement('canvas');el.appendChild(canvas);
    const type=spec.type, line=type==='line', donut=type==='doughnut'||type==='pie', combo=type==='combo', area=type.endsWith('area');
    const asLine=s=>combo&&(s.as==='line'||s.line===true), right=combo&&spec.series.some(s=>asLine(s)&&(s.axis==='right'||s.axis==='secondary'));
    const horizontal=type.endsWith('bar'), stacked=/^(stacked|percent)/.test(type), percent=type.startsWith('percent');
    const colors=(spec.colors||palette).map(c=>c.startsWith('#')?c:'#'+c);
    const hex=c=>c&&!String(c).startsWith('#')?'#'+c:c;
    const ticks={font:{family:spec.font||'Pretendard',size:spec.fontSize||16},color:spec.labelColor||'#61716B',padding:10};
    if(type==='scatter'||type==='bubble'){pptkitXY(canvas,spec,colors,hex,ticks,pptkitFormat);continue;}
    if(type==='radar'){pptkitRadar(canvas,spec,colors,hex,ticks);continue;}
    const totals=spec.categories.map((_,i)=>spec.series.reduce((t,s)=>t+s.values[i],0)||1);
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
      const valuesOff=spec.showValues===false||(area&&spec.showValues!==true);
      if(valuesOff&&!spec.callouts)return;
      const g=chart.ctx;g.save();g.font=`${ticks.font.size}px ${ticks.font.family}`;
      chart.data.datasets.forEach((ds,di)=>chart.getDatasetMeta(di).data.forEach((el,i)=>{
        const v=ds.data[i];if(v==null||ds.pptkitSkip||(ds.pptkitFmt&&!v))return;
        const said=spec.callouts&&di===chart.data.datasets.findIndex(d=>!d.pptkitTarget&&!(combo&&d.type==='line'))?spec.callouts[chart.data.labels[i]]:null;
        if(said!=null){  // html_deck: the point's label replaced by the callout, bold
          const base=String((Array.isArray(ds.backgroundColor)?ds.borderColor:ds.backgroundColor)||'#315EF5');
          const deep=base.startsWith('#')?'#'+[1,3,5].map(k=>Math.round(parseInt(base.slice(k,k+2),16)*0.75).toString(16).padStart(2,'0')).join(''):base;
          g.save();g.font=`700 ${ticks.font.size}px ${ticks.font.family}`;g.fillStyle=deep;g.textBaseline='middle';
          if(horizontal){g.textAlign='left';g.fillText(String(said),el.x+8,el.y);}
          else{g.textAlign='center';g.fillText(String(said),el.x,el.y-ticks.font.size*(line?1:0.8));}
          g.restore();return;}
        if(valuesOff)return;  // only the callouts were asked for
        if(ds.pptkitTarget){  // html_deck._target_spot: first or last category, above the line where the values stay under it
          const others=spec.series.filter(s=>s.role!=='target'), n=ds.data.length, peak=k=>Math.max(...others.map(s=>s.values[k]));
          const at=peak(0)<=peak(n-1)?0:n-1, above=peak(at)<ds.data[0];if(i!==at)return;
          g.save();g.font=`700 ${ticks.font.size}px ${ticks.font.family}`;g.fillStyle=ds.borderColor;g.textAlign='center';g.textBaseline='middle';
          g.fillText(ds.label,el.x,el.y+(above?-1:1)*ticks.font.size*0.9);g.restore();return;}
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
    const legend={display:(donut||spec.series.filter(s=>s.role!=='target').length>1)&&!spec.waterfall,position:spec.legend||'bottom',
      labels:{color:ticks.color,font:ticks.font,usePointStyle:true,boxWidth:8,padding:20,
        filter:(item,data)=>!(data.datasets[item.datasetIndex]||{}).pptkitTarget,
        sort:(a,b)=>a.datasetIndex-b.datasetIndex}};  // the series order, as in PowerPoint (draw order aside)
    if(donut){
      const s=spec.series[0];
      new Chart(canvas,{type:'doughnut',data:{labels:spec.categories,datasets:[{data:s.values,
        backgroundColor:(s.colors||colors).map(hex),borderColor:hex(spec.surface)||'#FFFFFF',borderWidth:2}]},
        options:{animation:false,responsive:true,maintainAspectRatio:false,cutout:type==='pie'?0:(spec.hole||60)+'%',
          plugins:{legend,tooltip:{enabled:false}}},plugins:[valueLabels]});
      continue;
    }
    new Chart(canvas,{type:line||area?'line':'bar',data:{labels:spec.categories,datasets:spec.series.map((s,k)=>{
      const color=hex(s.color)||colors[k%colors.length];
      if(s.role==='target')return {type:'line',label:s.name,data:s.values,yAxisID:'y',borderColor:hex(s.color)||'#5B6573',borderWidth:2.3,
        borderDash:[7,5],pointRadius:0,pointHoverRadius:0,fill:false,tension:0,order:0,pptkitTarget:true};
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
      layout:{padding:{top:spec.showValues===false&&!spec.callouts?10:28,right:horizontal?Math.max(56,...Object.values(spec.callouts||{}).map(t=>String(t).length*(spec.fontSize||16)*0.95+16)):16}},
      scales:{x:{ticks,stacked,offset:!horizontal,grid:{display:horizontal,color:spec.gridColor||'#DBE3DD',drawTicks:false},border:{display:false},
        ...(horizontal?valueScale:{})},
      y:{ticks,stacked,grid:{display:!horizontal,color:spec.gridColor||'#DBE3DD',drawTicks:false},border:{display:false},
        ...(!horizontal?valueScale:{})},
      ...(right?{y1:{position:'right',beginAtZero:true,grid:{display:false,drawTicks:false},border:{display:false},
        ticks:{...ticks,callback:v=>axisFmt(v)}}}:{})}
    },plugins:[valueLabels]});
  }
});
