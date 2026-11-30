// The same JSON is consumed by Chart.js for preview and python-pptx for export.
// Types: column, bar, line, stacked-column, stacked-bar, percent-column, percent-bar, doughnut.
window.pptkitReady=document.fonts.ready.then(()=>{
  const palette=['#315EF5','#F28C28','#13A89E','#8E5CD9','#C9CED6'];
  for(const el of document.querySelectorAll('[data-pptx="chart"]')){
    const spec=JSON.parse(document.getElementById(el.dataset.source).textContent);
    const canvas=document.createElement('canvas');el.appendChild(canvas);
    const type=spec.type, line=type==='line', donut=type==='doughnut';
    const horizontal=type.endsWith('bar'), stacked=/^(stacked|percent)/.test(type), percent=type.startsWith('percent');
    const colors=(spec.colors||palette).map(c=>c.startsWith('#')?c:'#'+c);
    const hex=c=>c&&!String(c).startsWith('#')?'#'+c:c;
    const totals=spec.categories.map((_,i)=>spec.series.reduce((t,s)=>t+s.values[i],0)||1);
    const ticks={font:{family:spec.font||'Pretendard',size:spec.fontSize||16},color:spec.labelColor||'#61716B',padding:10};
    // Value labels drawn the way the PowerPoint export places them, so the HTML review shows what the deck shows.
    const fmtCode=spec.labelFormat||(percent?'0"%"':spec.numberFormat||'#,##0');
    const decimals=((fmtCode.match(/0\.(0+)/)||[,''])[1]).length;
    const suffix=(fmtCode.match(/"([^"]*)"$/)||[,''])[1]+(spec.valueSuffix||'');
    const fmt=v=>(fmtCode.includes(',')?v.toLocaleString('en-US',{minimumFractionDigits:decimals,maximumFractionDigits:decimals}):v.toFixed(decimals))+suffix;
    const inkOn=c=>{const h=String(c).replace('#','');const [r,g,b]=[0,2,4].map(k=>parseInt(h.slice(k,k+2),16)/255);
      return 0.2126*r+0.7152*g+0.0722*b<0.6?'#FFFFFF':'#1F2933'};
    const valueLabels={id:'pptkitValues',afterDatasetsDraw(chart){
      if(spec.showValues===false)return;
      const g=chart.ctx;g.save();g.font=`${ticks.font.size}px ${ticks.font.family}`;
      chart.data.datasets.forEach((ds,di)=>chart.getDatasetMeta(di).data.forEach((el,i)=>{
        const v=ds.data[i];if(v==null)return;
        const fill=Array.isArray(ds.backgroundColor)?ds.backgroundColor[i]:ds.backgroundColor;
        let x=el.x,y=el.y,text=fmt(v),color=ticks.color;g.textAlign='center';g.textBaseline='middle';
        if(donut){const total=ds.data.reduce((a,b)=>a+b,0)||1;const p=el.tooltipPosition();x=p.x;y=p.y;
          text=spec.showPercent===false?fmt(v):Math.round(v/total*100)+'%';color=inkOn(fill);}
        else if(stacked){x=horizontal?(el.x+el.base)/2:el.x;y=horizontal?el.y:(el.y+el.base)/2;color=inkOn(fill);
          if(Math.abs(horizontal?el.x-el.base:el.y-el.base)<ticks.font.size*1.2)return;}
        else if(line){y=el.y-ticks.font.size;}
        else if(horizontal){x=el.x+8;g.textAlign='left';}
        else{y=el.y-ticks.font.size*0.8;}
        g.fillStyle=color;g.fillText(text,x,y);
      }));g.restore();}};
    const valueScale={beginAtZero:true,stacked,max:percent?100:spec.maxValue,ticks:{...ticks,stepSize:percent?25:spec.majorUnit,
      callback:percent?(v=>v+'%'):undefined},
      afterBuildTicks:axis=>{if(spec.majorUnit&&!percent)axis.ticks=axis.ticks.filter(t=>Math.abs(t.value/spec.majorUnit-Math.round(t.value/spec.majorUnit))<1e-8)}};
    const legend={display:donut||spec.series.length>1,position:spec.legend||'bottom',
      labels:{color:ticks.color,font:ticks.font,usePointStyle:true,boxWidth:8,padding:20}};
    if(donut){
      const s=spec.series[0];
      new Chart(canvas,{type:'doughnut',data:{labels:spec.categories,datasets:[{data:s.values,
        backgroundColor:(s.colors||colors).map(hex),borderColor:hex(spec.surface)||'#FFFFFF',borderWidth:2}]},
        options:{animation:false,responsive:true,maintainAspectRatio:false,cutout:(spec.hole||60)+'%',
          plugins:{legend,tooltip:{enabled:false}}},plugins:[valueLabels]});
      continue;
    }
    new Chart(canvas,{type:line?'line':'bar',data:{labels:spec.categories,datasets:spec.series.map((s,k)=>{
      const color=hex(s.color)||colors[k%colors.length];
      return {label:s.name,data:percent?s.values.map((v,i)=>v/totals[i]*100):s.values,
        backgroundColor:s.colors?s.colors.map(hex):color,borderColor:color,borderWidth:line?3:0,
        pointRadius:0,pointHoverRadius:0,tension:0,borderRadius:0,barPercentage:stacked?.75:.65,categoryPercentage:.8};
    })},options:{animation:false,responsive:true,maintainAspectRatio:false,indexAxis:horizontal?'y':'x',
      plugins:{legend,tooltip:{enabled:false}},
      layout:{padding:{top:spec.showValues===false?10:28,right:horizontal?56:16}},
      scales:{x:{ticks,stacked,offset:!horizontal,grid:{display:horizontal,color:spec.gridColor||'#DBE3DD',drawTicks:false},border:{display:false},
        ...(horizontal?valueScale:{})},
      y:{ticks,stacked,grid:{display:!horizontal,color:spec.gridColor||'#DBE3DD',drawTicks:false},border:{display:false},
        ...(!horizontal?valueScale:{})}}
    },plugins:[valueLabels]});
  }
});
