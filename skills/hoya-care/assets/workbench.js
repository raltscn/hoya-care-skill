"use strict";
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name="hoya-token"]').content;
const state={snapshot:null,editing:null,preview:null,photos:{}};
const stages=["unknown","cutting","acclimating","bud","expanding","hardening","stable","flowering","dormant","unhealthy"];
const stageNames={unknown:"未知",cutting:"扦插发根",acclimating:"缓苗服盆",bud:"新芽萌发",expanding:"新叶展开",hardening:"叶片硬化",stable:"稳定成株",flowering:"花期",dormant:"停长",unhealthy:"健康异常"};
const rackNames={compatible:"范围匹配",partial:"部分匹配",conflict:"范围冲突",unknown:"待核实"};
const tasks={"verify-identity":"核对身份","review-rack-or-measure":"检查位置或补测","no-intensified-cultivation":"暂不强化控养","inspect-current-substrate-roots-and-stage":"重新检查基质、根系与阶段","diagnose-root-or-health-concern":"诊断根系或健康问题","pause-intensified-cultivation":"暂停强化控养","complete-missing-observations":"补齐观察数据","review-watering-against-stage-and-substrate":"按实际阶段与基质复核浇水需要","monitor-no-water-trigger-from-this-record":"继续观察；本条记录未触发浇水复核"};
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);if(cls)n.className=cls;return n}
function show(id,obj){$(id).textContent=typeof obj==="string"?obj:JSON.stringify(obj,null,2)}
function status(text,error=false){show("status",text);$("status").classList.toggle("error",error)}
function bind(id,fn,event="click"){$(id).addEventListener(event,async e=>{try{await fn(e)}catch(err){status(err.message||String(err),true)}})}
function today(){const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-")}
function value(id){return $(id).value.trim()}
function numeric(id){return value(id)===""?null:Number(value(id))}
function rid(){return "R"+crypto.getRandomValues(new Uint32Array(4)).reduce((s,n)=>s+n.toString(16).padStart(8,"0"),"")}
async function api(op,data){
  const r=await fetch("/api/"+op,{method:"POST",headers:{"Content-Type":"application/json","X-Hoya-Token":token},body:JSON.stringify(data)});
  const out=await r.json();if(!r.ok)throw new Error(out.error||"请求失败");return out;
}
function opts(id,items){const el=$(id),old=el.value;el.replaceChildren();for(const [v,t] of items){const o=node("option",t);o.value=v;el.append(o)}if(items.some(x=>x[0]===old))el.value=old}
function tab(name){for(const el of document.querySelectorAll(".tab"))el.hidden=el.id!==name;for(const el of document.querySelectorAll("nav button"))el.classList.toggle("active",el.dataset.tab===name)}
for(const b of document.querySelectorAll("nav button"))b.addEventListener("click",()=>tab(b.dataset.tab));
for(const id of ["day","recordDate","placementDate","measureDate","sensorStart","sensorEnd"])$(id).value=today();
opts("stage",stages.map(s=>[s,stageNames[s]]));
const rangeKeys=[["day_temp_c","日温 ℃"],["night_temp_c","夜温 ℃"],["day_rh_pct","日 RH %"],["night_rh_pct","夜 RH %"],["ppfd","叶面 PPFD"],["hours","补光 h"]];
for(const [k,label] of rangeKeys){const row=node("div",undefined,"range-row");row.append(node("span",label));for(const end of ["min","max"]){const i=node("input");i.id="range_"+k+"_"+end;i.type="number";i.step="any";i.placeholder=end==="min"?"最低":"最高";i.setAttribute("aria-label",label+" "+i.placeholder);row.append(i)}$("rangeInputs").append(row)}

function plantById(id){return state.snapshot?.plants.find(p=>p.plant_id===id)}
function loadPlant(p){
  state.editing=p?JSON.parse(JSON.stringify(p)):null;
  $("pid").value=p?.plant_id||"";$("pid").readOnly=!!p;
  $("pname").value=p?.display_name||"";$("scientific").value=p?.scientific_name||"";
  $("identity").value=p?.identity_status||"unknown";$("identityUrl").value=p?.identity_url||"";
  $("stage").value=p?.stage||"unknown";
  if(p){for(const id of ["recordPlant","placementPlant","fertPlant"])$(id).value=p.plant_id}
}
function renderPlants(){
  const list=$("plants");list.replaceChildren();
  const q=value("search").toLowerCase();
  for(const p of state.snapshot.plan.plants){
    if(![p.display_name,p.plant_id].join(" ").toLowerCase().includes(q))continue;
    const div=node("div",undefined,"plant");
    div.append(node("h3",p.display_name+" · "+p.plant_id),node("p",stageNames[p.stage]+" / "+p.identity_status,"muted"),
               node("p","位置："+(p.rack.position_id||"未分配")+" · "+rackNames[p.rack.status]));
    const ul=node("ul");for(const t of p.tasks)ul.append(node("li",tasks[t]||t));div.append(ul);
    const b=node("button","查看 / 编辑");b.addEventListener("click",()=>loadPlant(plantById(p.plant_id)));div.append(b);list.append(div);
  }
  if(!list.children.length)list.append(node("p","暂无匹配的收藏记录。","muted"));
}
function renderRack(){
  const out=$("rackCards");out.replaceChildren();
  for(const pos of [...state.snapshot.positions,{position_id:null,name:"未分配"}]){
    const card=node("article");card.dataset.position=pos.position_id||"";card.classList.add("rack-target");card.addEventListener("dragover",e=>e.preventDefault());card.addEventListener("drop",e=>{e.preventDefault();const pid=e.dataTransfer.getData("text/x-hoya-plant");if(!plantById(pid))return;$("placementPlant").value=pid;$("placementPosition").value=card.dataset.position;show("dragPreview",plantById(pid).display_name+" → "+pos.name+"（待确认；实际移动后才保存）");$("placementDate").focus()});card.append(node("h3",pos.name),node("p",pos.position_id||"未分配","muted"));
    const m=pos.latest_measurement;
    if(m){card.append(node("p",m.date+" · "+m.basis,"muted"),node("pre",JSON.stringify(m.measured,null,2)))}
    else card.append(node("p","无实测记录","muted"));
    for(const p of state.snapshot.plan.plants.filter(p=>p.rack.position_id===pos.position_id)){
      const chip=node("p",p.display_name+" · "+rackNames[p.rack.status],"rack-chip");chip.draggable=true;chip.addEventListener("dragstart",e=>e.dataTransfer.setData("text/x-hoya-plant",p.plant_id));card.append(chip);
      if(p.rack.reasons?.length)card.append(node("small",p.rack.reasons.join("；"),"muted"));
    }out.append(card);
  }
}
function renderLabelSelect(){
  const out=$("labelSelect");out.replaceChildren();
  for(const p of state.snapshot.plants){
    const l=node("label"),c=node("input");c.type="checkbox";c.value=p.plant_id;l.append(c,document.createTextNode(" "+p.display_name+" · "+p.plant_id));out.append(l)
  }
}
async function refresh(){
  const s=await api("snapshot",{as_of:value("day")});state.snapshot=s;
  show("mode",s.write_enabled?"写入已启用 · 每次仍需确认":"只读模式 · 不修改收藏数据库");
  const counts=[["收藏植株",s.plants.length],["环境范围匹配",s.plan.plants.filter(p=>p.rack.status==="compatible").length],["待复核环境",s.plan.plants.filter(p=>p.rack.status!=="compatible").length]];
  $("metrics").replaceChildren(...counts.map(([k,v])=>{const d=node("div",undefined,"metric");d.append(node("small",k),node("strong",v));return d}));
  const choices=s.plants.map(p=>[p.plant_id,p.display_name+" · "+p.plant_id]);
  for(const id of ["recordPlant","placementPlant","fertPlant"])opts(id,choices);
  opts("placementPosition",[["","未分配"],...s.positions.map(p=>[p.position_id,p.name])]);
  opts("measurePosition",s.positions.map(p=>[p.position_id,p.name]));
  opts("archivePlant",choices);opts("sensorPosition",s.positions.map(p=>[p.position_id,p.name]));
  show("archiveStatus",s.archive_enabled?(s.write_enabled?"私有档案已配置 · 保存需确认":"私有档案已配置 · 只读"):"未配置私有档案；仅浏览器内标注");
  for(const id of ["archiveRefresh","archiveLoadA","archiveLoadB","sensorHistory"])$(id).disabled=!s.archive_enabled;
  for(const id of ["archiveSaveA","archiveSaveB","sensorArchiveSave"])$(id).disabled=!(s.archive_enabled&&s.write_enabled);
  for(const id of ["savePlant","saveRecord","savePlacement","saveRack","saveMeasure","batchApply"])$(id).disabled=!s.write_enabled;
  renderPlants();renderRack();renderLabelSelect();
  status("已读取本地收藏。未修改数据。");
}
async function commitBatch(batch){
  const out=await api("preview",{batch});show("batchOut",out);
  if(!state.snapshot.write_enabled){status("只读模式，预检通过但不会写入。");return false}
  if(!confirm("预检完成。确认写入真实本地数据库？\n"+JSON.stringify(out.counts,null,2)))return false;
  show("batchOut",await api("apply",{batch,confirm:true}));await refresh();status("记录已写入本地数据库。");return true;
}
bind("refresh",refresh);bind("search",renderPlants,"input");bind("newPlant",()=>loadPlant(null));
bind("savePlant",async()=>{
  const p={...(state.editing||{}),plant_id:value("pid"),display_name:value("pname"),scientific_name:value("scientific"),identity_status:value("identity"),identity_url:value("identityUrl"),stage:value("stage")};
  if(state.editing){
    if(confirm("确认更新现有植株？历史观察仍保留。重要变更请先通过 CLI 备份。")){
      await api("update-plant",{expected:state.editing,plant:p,confirm:true});loadPlant(null);await refresh();status("植株档案已更新。");
    }
  }else{await commitBatch({plant:[p]});loadPlant(null)}
});
bind("recordKind",()=>{const isCheck=value("recordKind")==="check";$("checkFields").hidden=!isCheck;$("eventFields").hidden=isCheck},"change");
bind("saveRecord",async()=>{
  const p=plantById(value("recordPlant"));if(!p)throw Error("请先选择植株");
  const kind=value("recordKind"),r={record_id:rid(),date:value("recordDate"),plant_id:p.plant_id,notes:value("notes")};
  if(kind==="check")Object.assign(r,{stage:p.stage,substrate:value("substrate"),roots:value("roots"),health:value("health"),method:value("method")});
  else Object.assign(r,{event:value("event"),water_ml:numeric("water"),fertilizer_g:numeric("grams"),n_ppm:numeric("ppm")});
  await commitBatch({[kind]:[r]});
});
bind("history",async()=>show("historyOut",await api("history",{as_of:value("day"),plant_id:value("recordPlant")})));
async function readTextFile(el,limit=2*1024*1024){const f=el.files[0];if(!f)throw Error("请选择文件");if(f.size>limit)throw Error("文件超过大小限制");return f.text()}
bind("batchFile",async()=>{$("batchText").value=await readTextFile($("batchFile"));state.preview=null},"change");
bind("batchText",()=>state.preview=null,"input");
bind("batchPreview",async()=>{const text=value("batchText"),out=await api("preview",{batch:JSON.parse(text)});state.preview=text;show("batchOut",out);status("预检完成，未写入。")});
bind("batchApply",async()=>{const text=value("batchText");if(state.preview!==text)throw Error("请先预检当前内容");await commitBatch(JSON.parse(text));state.preview=null});
bind("saveRack",()=>commitBatch({position:[{position_id:value("rackId"),name:value("rackName")}]}));
bind("saveMeasure",()=>{const measured={};for(const [k] of rangeKeys){const a=numeric("range_"+k+"_min"),b=numeric("range_"+k+"_max");if((a===null)!==(b===null))throw Error("范围需要同时填写最低与最高");measured[k]=a===null?null:[a,b]}return commitBatch({measurement:[{record_id:rid(),date:value("measureDate"),position_id:value("measurePosition"),basis:value("measureBasis"),method:value("measureMethod"),measured}]})});
bind("savePlacement",async()=>{if(await commitBatch({placement:[{record_id:rid(),date:value("placementDate"),plant_id:value("placementPlant"),position_id:value("placementPosition")||null}]}))show("dragPreview","")});
bind("fertFile",async()=>{$("fertJson").value=await readTextFile($("fertFile"))},"change");
bind("fertCalc",async()=>{const profile=JSON.parse(value("fertJson"));if(profile.plant_id&&profile.plant_id!==value("fertPlant"))throw Error("档案植株编号与当前选择不一致");profile.plant_id=value("fertPlant");show("fertOut",await api("fertilizer",{as_of:value("day"),profile}))});
function renderLabels(){
  const out=$("printArea");out.replaceChildren();const copies=Number(value("labelCopies"));if(!Number.isInteger(copies)||copies<1||copies>10)throw Error("份数须为1–10");const height=value("labelHeight");if(!["15","18","22"].includes(height))throw Error("标签高度不支持");
  for(const c of $("labelSelect").querySelectorAll("input:checked")){
    const p=plantById(c.value);if(!p)continue;
    const card=node("div",undefined,"label-card"),latin=node("div",undefined,"latin");
    let name=p.scientific_name||"H. sp.";
    if(p.identity_status==="unknown")name="H. sp.";
    const m=name.match(/^(?:Hoya|H\.)\s+([a-z][a-z-]*)(.*)$/);
    if(m&&m[1]!=="sp"&&m[1]!=="aff"&&m[1]!=="cf"){latin.append(node("i","H. "+m[1]),document.createTextNode(m[2]))}
    else latin.textContent=name;
    card.classList.add("label-h"+height);card.append(latin,node("div",p.display_name,"cn"));for(let i=0;i<copies;i++)out.append(card.cloneNode(true));
  }
  if($("labelCalibration").checked){const rule=node("div","50 mm 校准线","calibration");out.append(rule)}
  const clipped=Array.from(out.querySelectorAll(".label-card")).some(el=>el.scrollHeight>el.clientHeight+1||el.scrollWidth>el.clientWidth+1);if(clipped)status("有标签文字溢出，请改用较高模板或核对名称。",true);
}
bind("makeLabels",renderLabels);bind("printLabels",()=>{renderLabels();if(!$("printArea").querySelector(".label-card"))throw Error("请选择需要打印的植株");window.print()});

// Photos stay in the browser unless explicitly archived to the authorized loopback service. Raster masks use canvas resolution, not original pixels.
function photoState(key){
  const canvas=$("canvas"+key);return {key,canvas,ctx:canvas.getContext("2d"),img:null,hash:null,url:null,mode:"leaf",points:[],leaf:[],silver:[],silverZero:false,length:null,width:null,rect:null,loadId:0};
}
function resetMarks(p){p.suggestion=null;p.points=[];p.leaf=[];p.silver=[];p.silverZero=false;p.length=null;p.width=null;p.mode="leaf"}
function drawPath(ctx,points,closed,stroke,fill){
  if(!points.length)return;
  ctx.beginPath();ctx.moveTo(...points[0]);for(const v of points.slice(1))ctx.lineTo(...v);if(closed)ctx.closePath();
  if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=2;ctx.stroke()}
}
function drawPhoto(p){
  const c=p.canvas,x=p.ctx;x.clearRect(0,0,c.width,c.height);
  if(p.img&&p.rect)x.drawImage(p.img,...p.rect);
  if(p.suggestion)drawPath(x,p.suggestion,true,"#ff9830","rgba(255,152,48,.22)");
  for(const poly of p.leaf)drawPath(x,poly,true,"#46e28e","rgba(35,180,100,.15)");
  for(const poly of p.silver)drawPath(x,poly,true,"#ffcf50","rgba(255,200,30,.25)");
  if(p.length)drawPath(x,p.length,false,"#ff7560");
  if(p.width)drawPath(x,p.width,false,"#60b8ff");
  drawPath(x,p.points,false,"#ffffff");
  for(const [a,b] of p.points){x.fillStyle="#ffb332";x.beginPath();x.arc(a,b,3,0,Math.PI*2);x.fill()}
  show("photoOut"+p.key,p.img?annotation(p).annotations:"尚未选择照片");
}
function mask(p,polys){
  const c=document.createElement("canvas");c.width=p.canvas.width;c.height=p.canvas.height;
  const x=c.getContext("2d",{willReadFrequently:true});
  for(const poly of polys)drawPath(x,poly,true,null,"#fff");
  return x.getImageData(0,0,c.width,c.height).data;
}
function annotation(p){
  const ann={};
  const dist=points=>Math.hypot(points[0][0]-points[1][0],points[0][1]-points[1][1]);
  if(p.length&&p.width&&dist(p.width)>0&&dist(p.length)>0){
    ann.leaf_length_px=dist(p.length);ann.leaf_width_px=dist(p.width);
    ann.projected_ratio=ann.leaf_length_px/ann.leaf_width_px;
  }
  if(p.leaf.length){
    const leaf=mask(p,p.leaf),silver=mask(p,p.silver);let total=0,inside=0;
    for(let i=3;i<leaf.length;i+=4)if(leaf[i]>=128){total++;if(silver[i]>=128)inside++}
    if(total&&(p.silver.length||p.silverZero)){ann.leaf_pixels=total;ann.silver_pixels=inside;ann.annotated_silver_pct=100*inside/total}
    else if(total)ann.leaf_pixels_pending_silver_annotation=total;
  }
  return {raster_width:p.canvas.width,raster_height:p.canvas.height,annotations:ann,marks:{leaf:p.leaf,silver:p.silver,silver_zero:p.silverZero,length:p.length,width:p.width},method:"人工轮廓与区域标注；银斑与叶片掩膜交集",sha256:p.hash};
}
async function loadPhoto(p,file){
  if(!file)throw Error("请选择照片");
  if(!["image/jpeg","image/png"].includes(file.type)||file.size>16*1024*1024)throw Error("仅支持不超过16MiB的JPEG/PNG");
  const id=++p.loadId,bytes=await file.arrayBuffer();
  const a=new Uint8Array(bytes);if(!(a[0]===255&&a[1]===216&&a[2]===255)&&![137,80,78,71,13,10,26,10].every((v,i)=>a[i]===v))throw Error("图片文件签名不匹配");
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
  const url=URL.createObjectURL(file),img=new Image();
  try{img.src=url;await img.decode();if(!img.naturalWidth||!img.naturalHeight||img.naturalWidth*img.naturalHeight>40e6)throw Error("图像尺寸超过限制");
    if(id!==p.loadId)return;
    p.img=img;p.hash=hash;p.file=file;p.archived=null;resetMarks(p);
    p.canvas.dataset.photoHash=hash;
    $("photoDate"+p.key).value="";$("archiveRights").checked=false;
    const scale=Math.min(p.canvas.width/img.naturalWidth,p.canvas.height/img.naturalHeight),w=img.naturalWidth*scale,h=img.naturalHeight*scale;
    p.rect=[(p.canvas.width-w)/2,(p.canvas.height-h)/2,w,h];drawPhoto(p);
    $("photoComparable").checked=false;show("photoCompare","照片已更新，请重新确认比较条件。");
  }finally{URL.revokeObjectURL(url)}
}
function finish(p){
  if(["leaf","silver"].includes(p.mode)&&p.points.length>=3){if(p.points.length>10000){status("标注点数超过限制。",true);return}p[p.mode].push(p.points.slice());if(p.mode==="silver")p.silverZero=false;p.points=[];drawPhoto(p)}
}
for(const key of ["A","B"]){
  const p=photoState(key);state.photos[key]=p;
  bind("photo"+key,e=>loadPhoto(p,e.target.files[0]),"change");
  const drop=$("drop"+key);
  drop.addEventListener("dragover",e=>e.preventDefault());
  drop.addEventListener("drop",async e=>{e.preventDefault();try{await loadPhoto(p,e.dataTransfer.files[0])}catch(err){status(err.message,true)}});
  $("tools"+key).addEventListener("click",e=>{
    const mode=e.target.dataset.mode;if(!mode)return;
    if(mode==="undo"){
      if(p.points.length)p.points.pop();else if(p.mode==="leaf"){p.leaf.pop();p.silver=[];p.silverZero=false}else if(p.mode==="silver"){p.silver.pop();p.silverZero=false}else if(["length","width"].includes(p.mode))p[p.mode]=null;else p.suggestion=null
    }else if(mode==="assist"){p.mode=mode;p.points=[];p.suggestion=null}else if(mode==="accept"){if(!p.suggestion){status("尚无候选轮廓。",true);return}p.leaf=[p.suggestion];p.silver=[];p.silverZero=false;p.length=null;p.width=null;p.suggestion=null;p.points=[];p.mode="leaf"}else if(mode==="reject"){p.suggestion=null;p.mode="leaf";p.points=[]}else if(mode==="clear")resetMarks(p);else if(mode==="zero"){p.suggestion=null;if(!p.img||!p.leaf.length){status("请先完成叶片轮廓。",true);return}p.silver=[];p.points=[];p.silverZero=true}else if(mode==="finish")finish(p);else{p.points=[];p.suggestion=null;p.mode=mode}drawPhoto(p)
  });
  p.canvas.addEventListener("click",e=>{
    if(!p.img)return;const r=p.canvas.getBoundingClientRect(),pt=[(e.clientX-r.left)/r.width*p.canvas.width,(e.clientY-r.top)/r.height*p.canvas.height];
    const [x,y,w,h]=p.rect;if(pt[0]<x||pt[0]>x+w||pt[1]<y||pt[1]>y+h)return;
    if(p.mode==="assist"){try{p.suggestion=assistContour(p,pt,Number(value("tolerance"+key)));drawPhoto(p);status("候选轮廓仅为颜色辅助，请人工核对后确认。")}catch(err){p.suggestion=null;drawPhoto(p);status(err.message,true)}return}
    p.points.push(pt);
    if(["length","width"].includes(p.mode)&&p.points.length===2){p[p.mode]=p.points.slice();p.points=[]}
    drawPhoto(p)
  });
  p.canvas.addEventListener("dblclick",()=>finish(p));
}
function comparePhoto(){
  const a=state.photos.A,b=state.photos.B;
  if(!a.img||!b.img||!$("photoComparable").checked||!value("photoCohort"))throw Error("请加载两张照片并人工确认可比条件");
  if(a.points.length||b.points.length||a.suggestion||b.suggestion)throw Error("请先完成或丢弃候选标注");
  if(a.hash===b.hash||!value("photoDateA")||!value("photoDateB")||value("photoDateA")>=value("photoDateB"))throw Error("需要不同照片及递增拍摄日期");
  if(a.archived&&b.archived&&(a.archived.plant_id!==b.archived.plant_id||a.archived.cohort!==b.archived.cohort))throw Error("归档植株或样本说明不同，不能比较");
  const x=annotation(a),y=annotation(b),diff={};
  for(const k of ["projected_ratio","annotated_silver_pct"])if(k in x.annotations&&k in y.annotations)diff[k]={before:x.annotations[k],after:y.annotations[k],change:y.annotations[k]-x.annotations[k],unit:k==="annotated_silver_pct"?"百分点":"投影比"};
  if(!Object.keys(diff).length)throw Error("没有共同已完成的标注指标");
  return {cohort:value("photoCohort"),before:{date:value("photoDateA"),...x},after:{date:value("photoDateB"),...y},changes:diff,comparison:"用户确认拍摄条件，仍存在手工标注及透视误差",causal_inference:false};
}
bind("comparePhoto",()=>show("photoCompare",comparePhoto()));
function downloadJson(obj,name){const url=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:"application/json"}));const a=node("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
bind("downloadPhoto",()=>downloadJson(comparePhoto(),"hoya-photo-comparison.json"));
for(const key of ["A","B"])bind("download"+key,()=>{const p=state.photos[key];if(!p.img||!value("photoDate"+key)||!value("photoCohort"))throw Error("请加载照片并填写日期及样本说明");downloadJson({cohort:value("photoCohort"),date:value("photoDate"+key),...annotation(p)},"hoya-photo-"+key+".json")});
bind("copyPrompt",async()=>{await navigator.clipboard.writeText(value("diagnosisPrompt"));status("已复制诊断指令。请在 Codex 中附上原始授权照片。")});

// Trend charts: missing values produce breaks rather than zero or interpolated points.
function svgElement(tag,attrs){const el=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs||{}))el.setAttribute(k,v);return el}
function trendChart(title,rows,get,unit){
  const wrap=node("div");wrap.append(node("h3",title+" · "+unit));
  const vals=rows.map(get),valid=vals.filter(Number.isFinite);
  if(!valid.length){wrap.append(node("p","没有有效覆盖数据","muted"));return wrap}
  const lo=Math.min(...valid),hi=Math.max(...valid),span=hi-lo||1;
  const svg=svgElement("svg",{viewBox:"0 0 760 175",class:"trend",role:"img","aria-label":title});
  const x=i=>48+i*680/Math.max(1,rows.length-1),y=v=>139-(v-lo)/span*110;
  svg.append(svgElement("path",{d:"M48 20 V139 H730",stroke:"#849386",fill:"none"}));
  for(const [v,py] of [[lo,139],[hi,29]]){const t=svgElement("text",{x:43,y:py+3,"text-anchor":"end","font-size":11,fill:"#46594b"});t.textContent=v.toFixed(2);svg.append(t)}
  vals.forEach((v,i)=>{
    if(!Number.isFinite(v))return;
    if(i&&Number.isFinite(vals[i-1]))svg.append(svgElement("line",{x1:x(i-1),y1:y(vals[i-1]),x2:x(i),y2:y(v),stroke:"#5d8b68","stroke-width":2}));
    const dot=svgElement("circle",{cx:x(i),cy:y(v),r:4,fill:"#365c45"}),t=svgElement("title");t.textContent=rows[i].date+": "+v.toFixed(3)+" "+unit;dot.append(t);svg.append(dot);
  });
  for(const i of [...new Set([0,rows.length-1])]){const t=svgElement("text",{x:x(i),y:160,"font-size":10,"text-anchor":i===0?"start":"end",fill:"#46594b"});t.textContent=rows[i].date;svg.append(t)}
  wrap.append(svg);return wrap;
}
function renderSensors(rows){
  const charts=$("sensorCharts");charts.replaceChildren(
    trendChart("空气温度（覆盖时间均值）",rows,r=>r.summary.air_temp_c.covered_time_mean,"℃"),
    trendChart("空气湿度（覆盖时间均值）",rows,r=>r.summary.rh_pct.covered_time_mean,"%"),
    trendChart("空气 VPD（覆盖时间均值）",rows,r=>r.summary.air_vpd_kpa.covered_time_mean,"kPa"),
    trendChart("叶片 VPD（配对叶温，覆盖时间均值）",rows,r=>r.summary.leaf_vpd_kpa.covered_time_mean,"kPa"),
    trendChart("完整覆盖日 DLI",rows,r=>r.daily_dli_mol_m2,"mol/m²/day"));
  const t=node("table"),head=node("tr");for(const s of ["日期","空气温度 ℃ / 覆盖率","RH % / 覆盖率","空气VPD / 覆盖率","叶VPD / 覆盖率","全日DLI","已覆盖光积分 / 覆盖率"])head.append(node("th",s));t.append(head);
  const f=v=>Number.isFinite(v)?v.toFixed(2):"—",pair=s=>f(s.covered_time_mean)+" / "+f(s.coverage_pct)+"%";
  for(const r of rows){const tr=node("tr");for(const s of [r.date,pair(r.summary.air_temp_c),pair(r.summary.rh_pct),pair(r.summary.air_vpd_kpa),pair(r.summary.leaf_vpd_kpa),f(r.daily_dli_mol_m2),f(r.covered_light_integral_mol_m2)+" / "+f(r.summary.ppfd_umol_m2_s.coverage_pct)+"%"])tr.append(node("td",s));t.append(tr)}$("sensorTable").replaceChildren(t)
}
bind("analyze",async()=>{const csv=await readTextFile($("sensorFile"),1500*1024);const rows=await api("sensor",{csv,start:value("sensorStart"),end:value("sensorEnd"),offset:value("offset"),gap_seconds:numeric("gap")});renderSensors(rows);status("已分析 CSV，未写入数据库。")});
tab("collection");refresh().catch(e=>status(e.message,true));
