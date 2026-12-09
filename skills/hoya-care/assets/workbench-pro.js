"use strict";
// Deterministic radial color search: works best on an isolated leaf of similar color.
// It intentionally proposes only a contour; human review is mandatory.
function assistContour(p,seed,tolerance){
  if(!p.img||!Number.isFinite(tolerance)||tolerance<15||tolerance>130)throw Error("请先加载照片并设置容差");
  const c=document.createElement("canvas");c.width=480;c.height=360;
  const ctx=c.getContext("2d",{willReadFrequently:true});ctx.drawImage(p.img,...p.rect);
  const pix=ctx.getImageData(0,0,c.width,c.height).data;
  const [x,y,w,h]=p.rect, sx=Math.round(seed[0]),sy=Math.round(seed[1]);
  const inside=(a,b)=>a>=Math.ceil(x)&&a<Math.floor(x+w)&&b>=Math.ceil(y)&&b<Math.floor(y+h)&&a>=0&&a<480&&b>=0&&b<360;
  if(!inside(sx,sy))throw Error("种子点需要位于图片内");
  const i=(sy*480+sx)*4, ref=[pix[i],pix[i+1],pix[i+2]];
  if(pix[i+3]<200)throw Error("种子点透明");
  const match=(a,b)=>{if(!inside(a,b))return false;const j=(b*480+a)*4;return pix[j+3]>=200&&Math.hypot(pix[j]-ref[0],pix[j+1]-ref[1],pix[j+2]-ref[2])<=tolerance};
  const contour=[];let touches=0;
  for(let k=0;k<96;k++){
    const angle=2*Math.PI*k/96,dx=Math.cos(angle),dy=Math.sin(angle);
    let last=[sx,sy],miss=0;
    for(let r=1;r<601;r++){
      const a=Math.round(sx+dx*r),b=Math.round(sy+dy*r);
      if(!inside(a,b)){touches++;break}
      if(match(a,b)){last=[a,b];miss=0}else if(++miss>=3)break;
    }
    contour.push(last);
  }
  const area=Math.abs(contour.reduce((sum,v,i)=>{const q=contour[(i+1)%contour.length];return sum+v[0]*q[1]-q[0]*v[1]},0))/2;
  if(area<150||area>w*h*.85||touches>24)throw Error("候选区域太小、太大或触及边界；请调整种子/容差，或改用手工标注");
  return contour;
}
let archiveList=[];
let archiveGeneration=0;
async function listArchive(){
  const plant=value("archivePlant"),g=++archiveGeneration;
  const rows=await api("archive-list",{plant_id:plant});
  if(g!==archiveGeneration||plant!==value("archivePlant"))return;
  archiveList=rows;opts("archivePhoto",rows.map(p=>[p.photo_id,p.day+" · "+p.cohort+" · v"+p.rev]));
  opts("archiveRev",[["","最新"]]);status(rows.length?"已读取历史照片。":"该植株暂无照片档案。");
}
bind("archiveRefresh",listArchive);
bind("archivePlant",()=>{archiveGeneration++;archiveList=[];opts("archivePhoto",[]);opts("archiveRev",[["","最新"]])},"change");
bind("archivePhoto",()=>opts("archiveRev",[["","最新"]]),"change");
function asBase64(file){return new Promise((resolve,reject)=>{const r=new FileReader();r.onerror=()=>reject(Error("无法读取照片"));r.onload=()=>resolve(String(r.result).split(",")[1]);r.readAsDataURL(file)})}
function blobFile(raw,mime){const s=atob(raw),a=new Uint8Array(s.length);for(let i=0;i<s.length;i++)a[i]=s.charCodeAt(i);return new File([a],"archived."+ (mime==="image/png"?"png":"jpg"),{type:mime})}
async function loadArchive(key){
  const id=value("archivePhoto");if(!archiveList.some(p=>p.photo_id===id&&p.plant_id===value("archivePlant")))throw Error("请先读取并选择当前植株历史照片");
  const p=state.photos[key],oldLoad=p.loadId;
  const rec=await api("archive-load",{photo_id:id,rev:value("archiveRev")?Number(value("archiveRev")):null});
  if(p.loadId!==oldLoad||id!==value("archivePhoto"))throw Error("选择已改变，请重新载入");
  await loadPhoto(p,blobFile(rec.image_base64,rec.mime));
  if(p.hash!==rec.sha||p.loadId!==oldLoad+1||id!==value("archivePhoto"))throw Error("载入期间照片已改变或哈希不符");
  p.leaf=rec.marks.leaf;p.silver=rec.marks.silver;p.silverZero=rec.marks.silver_zero;p.length=rec.marks.length;p.width=rec.marks.width;p.archived={photo_id:rec.photo_id,rev:rec.rev,plant_id:rec.plant_id,day:rec.day,cohort:rec.cohort};
  $("photoDate"+key).value=rec.day;$("photoCohort").value=rec.cohort;$("photoComparable").checked=false;
  opts("archiveRev",[["","最新"],...rec.revisions.map(v=>[String(v),"v"+v])]);
  drawPhoto(p);status("已载入 "+rec.photo_id+" v"+rec.rev+"；可编辑后保存新版本");
}
async function saveArchive(key){
  const p=state.photos[key],plant=value("archivePlant"),day=value("photoDate"+key),cohort=value("photoCohort");
  if(!p.file||!p.hash||!plant||!day||!cohort||!$("archiveRights").checked)throw Error("请选择植株、照片、日期、样本说明并确认照片权利");
  if(p.points.length||p.suggestion)throw Error("请先完成或取消未完成标注/候选轮廓");
  if(p.archived&&(p.archived.plant_id!==plant||p.archived.day!==day||p.archived.cohort!==cohort))throw Error("历史记录身份/日期/样本说明不可改；重新载入原始新照片建立记录");
  const digest=p.hash,load=p.loadId,prior=p.archived;
  const payload={plant_id:plant,photo_id:prior?.photo_id||rid(),expected_rev:prior?.rev||0,day,cohort,sha:digest,rights:"authorized",marks:JSON.parse(JSON.stringify(annotation(p).marks)),confirm:true};
  if(!confirm("确认在授权的本机私有档案中保存原图和标注？原图可能含隐私元数据，不会发送至外部服务。"))return;
  if(!prior){payload.mime=p.file.type;payload.image_base64=await asBase64(p.file)}
  if(p.loadId!==load||p.hash!==digest)throw Error("照片已改变，请重新确认");
  const result=await api("archive-save-photo",payload);
  if(p.loadId===load&&p.hash===digest)p.archived={photo_id:result.photo_id,rev:result.rev,plant_id:plant,day,cohort};
  await listArchive();status("已保存本机档案 "+result.photo_id+" v"+result.rev);
}
for(const key of ["A","B"]){bind("archiveLoad"+key,()=>loadArchive(key));bind("archiveSave"+key,()=>saveArchive(key))}
bind("sensorArchiveSave",async()=>{
  const csv=await readTextFile($("sensorFile"),1500*1024),position_id=value("sensorPosition");
  if(!position_id)throw Error("选择实际养护位置");
  const data={csv,start:value("sensorStart"),end:value("sensorEnd"),offset:value("offset"),gap_seconds:numeric("gap"),position_id,confirm:true};
  const preview=await api("sensor",data);
  if(!confirm("确认保存 "+preview.length+" 天的本机日摘要？原始CSV请另行保留；冲突不覆盖。"))return;
  const out=await api("archive-save-sensor",data);renderSensors(preview);status("已保存 "+out.inserted+" 天；重复跳过 "+out.skipped+" 天");
});
bind("sensorHistory",async()=>{
  const start=value("sensorStart"),end=value("sensorEnd"),position_id=value("sensorPosition"),offset=value("offset");
  const data=await api("archive-sensor-history",{position_id,start,end,offset});
  const map=new Map(data.map(x=>[x.date,x.summary])),rows=[];
  const cur=new Date(start+"T00:00:00Z"),last=new Date(end+"T00:00:00Z");
  for(;cur<=last;cur.setUTCDate(cur.getUTCDate()+1)){
    const day=cur.toISOString().slice(0,10);
    if(map.has(day)){rows.push(map.get(day));continue}
    const summary={};for(const k of ["air_temp_c","rh_pct","ppfd_umol_m2_s","air_vpd_kpa","leaf_vpd_kpa"])summary[k]={covered_time_mean:null,coverage_pct:0};
    rows.push({date:day,summary,daily_dli_mol_m2:null,covered_light_integral_mol_m2:null});
  }
  renderSensors(rows);status("已读取 "+data.length+" 个有档案的日期；空白日期不插值。");
});
