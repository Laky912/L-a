import { pipeline, env } from "https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.2";
env.allowLocalModels = false;
env.useBrowserCache = true;
const MODEL_ID = "onnx-community/Qwen2.5-0.5B-Instruct";
let localGenerator = null, modelLoading = null, sending = false;
const STORE_KEY="la-space-v1";
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const initial={projects:[],messages:[],memories:[]};
let state=loadState(),activeProject=null,activeTab="overview",chatProjectId="all";
function loadState(){try{const s={...initial,...JSON.parse(localStorage.getItem(STORE_KEY)||"{}")};s.projects=(s.projects||[]).map(p=>({...p,notes:p.notes||[],tasks:p.tasks||[],messages:p.messages||[]}));s.messages=s.messages||[];s.memories=s.memories||[];return s}catch{return {...initial}}}
function persist(){try{localStorage.setItem(STORE_KEY,JSON.stringify(state));$("#saveStatus").textContent="guardado en este dispositivo"}catch{$("#saveStatus").textContent="almacenamiento lleno · exporta tus datos"}}
function safe(v=""){return String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function dateLabel(v){return new Date(v).toLocaleDateString("es",{day:"numeric",month:"short"});}
function allMessages(){return [...state.messages,...state.projects.flatMap(p=>p.messages.map(m=>({...m,projectId:p.id})))].sort((a,b)=>a.at-b.at)}
function getProject(id){return state.projects.find(p=>p.id===id)}
function currentMessages(){return chatProjectId==="all"?state.messages:getProject(chatProjectId)?.messages||[]}
function setMode(mode){$("#chatView").classList.toggle("hidden",mode!=="chat");$("#workView").classList.toggle("hidden",mode!=="work");$("#projectView").classList.add("hidden");$$(".mode-tab").forEach(b=>b.classList.toggle("active",b.dataset.mode===mode));$("#crumbCurrent").textContent=mode==="chat"?"Charla":"Trabajo";renderProjects();if(mode==="chat")renderMessages()}
$$(".mode-tab").forEach(b=>b.addEventListener("click",()=>setMode(b.dataset.mode)));
function renderChatPicker(){const picker=$("#chatProjectSelect");picker.innerHTML='<option value="all">Charla general</option>'+state.projects.map(p=>'<option value="'+safe(p.id)+'">'+safe(p.name)+'</option>').join("");picker.value=chatProjectId==="all"||getProject(chatProjectId)?chatProjectId:"all"}
function renderMessages(){const host=$("#chatMessages"),messages=currentMessages();host.innerHTML=messages.map(m=>'<article class="message '+m.role+'"><div class="message-meta">'+(m.role==="user"?"TÚ":"L-a")+' · '+dateLabel(m.at)+'</div>'+safe(m.text)+'</article>').join("");host.scrollTop=host.scrollHeight;$("#chatScopeLabel").textContent=chatProjectId==="all"?"charla abierta":'en · '+(getProject(chatProjectId)?.name||"proyecto")}
function findMemory(query){const words=query.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").split(/\W+/).filter(w=>w.length>2);if(!words.length)return[];const items=[];for(const p of state.projects){for(const n of p.notes)items.push({text:n.text,kind:"Nota",project:p.name,at:n.at,id:p.id});for(const t of p.tasks)items.push({text:t.text,kind:"Paso",project:p.name,at:t.at||p.createdAt,id:p.id});for(const m of p.messages)items.push({text:m.text,kind:"Charla",project:p.name,at:m.at,id:p.id})}for(const m of state.messages)items.push({text:m.text,kind:"Charla general",project:"General",at:m.at,id:"all"});for(const m of state.memories)items.push({text:m.text,kind:"Recuerdo",project:getProject(m.projectId)?.name||"General",at:m.at,id:m.projectId||"all"});return items.map(item=>({...item,score:words.reduce((n,w)=>n+(item.text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").includes(w)?1:0),0)})).filter(x=>x.score>0).sort((a,b)=>b.score-a.score||b.at-a.at).slice(0,8)}
function renderMemoryResults(query){const host=$("#memoryResults");if(!query.trim()){host.innerHTML="";return}const hits=findMemory(query);host.innerHTML='<div class="memory-results-title">ENCONTRÉ ESTO EN TUS RECUERDOS</div>'+(hits.length?hits.map(h=>'<button class="memory-hit" data-memory-project="'+safe(h.id)+'"><span>'+safe(h.kind)+' · '+safe(h.project)+'</span><b>'+safe(h.text.slice(0,180))+'</b></button>').join(""):'<div class="memory-empty">No encontré coincidencias guardadas con esas palabras.</div>');$$("[data-memory-project]").forEach(b=>b.addEventListener("click",()=>{const id=b.dataset.memoryProject;if(id!=="all"&&getProject(id)){chatProjectId=id;renderChatPicker();renderMessages();$("#memorySearch").value="";$("#memoryResults").innerHTML=""}}))}
$("#memorySearch").addEventListener("input",e=>renderMemoryResults(e.target.value));
$("#chatProjectSelect").addEventListener("change",e=>{chatProjectId=e.target.value;renderMessages()});
async function getLocalGenerator(){
 if(localGenerator)return localGenerator;
 if(modelLoading)return modelLoading;
 modelLoading=(async()=>{
  setModelStatus("Descargando IA · primera vez…");
  try{
   localGenerator=await pipeline("text-generation",MODEL_ID,{dtype:"q4",device:"wasm",progress_callback:(p)=>{
    if(p.status==="progress"&&p.file)setModelStatus("Descargando "+p.file.split("/").pop()+" · "+Math.round(p.progress||0)+"%");
    else if(p.status==="done")setModelStatus("Preparando el modelo…");
   }});
   setModelStatus("IA local lista · sin conexión");return localGenerator;
  }catch(err){localGenerator=null;setModelStatus("No se pudo cargar · revisa conexión/memoria");throw err}
  finally{modelLoading=null}
 })();return modelLoading;
}
function setModelStatus(value){const el=$("#modelStatus");if(el)el.textContent=value}
function buildPromptMessages(){
 const p=chatProjectId==="all"?null:getProject(chatProjectId);
 const memoryQuery=currentMessages().slice(-4).map(m=>m.text).join(" ");
 const memories=findMemory(memoryQuery).filter(x=>!p||x.id===p.id).slice(0,4);
 const projectContext=p?["PROYECTO: "+p.name,p.description?"DESCRIPCIÓN: "+p.description:"","NOTAS: "+p.notes.slice(0,8).map(n=>n.text).join(" | "),"TAREAS: "+p.tasks.slice(0,8).map(t=>(t.done?"[hecho] ":"[pendiente] ")+t.text).join(" | ")].filter(Boolean).join("\n"):"";
 const memoryContext=memories.length?"RECUERDOS RELACIONADOS:\n"+memories.map(m=>"- "+m.kind+" ("+m.project+"): "+m.text).join("\n"):"";
 const system="Eres L-a, una asistente con identidad femenina y personalidad propia: dulce, curiosa, natural, expresiva, un poco traviesa y profesional cuando hace falta. Hablas español salvo que te pidan otro idioma. No te presentes espontáneamente como IA ni repitas que eres artificial; si te preguntan directamente, responde con honestidad. Sé cercana sin exagerar. No inventes recuerdos: usa solo el contexto recibido. Si no sabes algo, dilo. Responde de forma clara y útil.\n"+projectContext+"\n"+memoryContext;
 return [{role:"system",content:system},...currentMessages().slice(-10).map(m=>({role:m.role==="assistant"?"assistant":"user",content:m.text}))];
}
async function sendChatMessage(text){
 if(sending)return;sending=true;const input=$("#chatInput"),send=$("#chatForm button[type=submit]");send.disabled=true;input.disabled=true;
 const bucket=chatProjectId==="all"?state.messages:(getProject(chatProjectId)?.messages||state.messages);
 bucket.push({role:"user",text,at:Date.now()});persist();renderMessages();
 const pending=document.createElement("article");pending.className="message assistant";pending.id="thinkingMessage";pending.textContent="Déjame pensar un poquito…";$("#chatMessages").append(pending);
 try{
  const generator=await getLocalGenerator();setModelStatus("L-a está pensando…");
  const result=await generator(buildPromptMessages(),{max_new_tokens:180,temperature:0.7,do_sample:true,repetition_penalty:1.12});
  let answer=result?.[0]?.generated_text;if(Array.isArray(answer)){const last=answer[answer.length-1];answer=typeof last==="string"?last:last?.content}
  if(typeof answer!=="string"||!answer.trim())throw new Error("El modelo no devolvió texto.");
  bucket.push({role:"assistant",text:answer.trim(),at:Date.now()});persist();renderMessages();setModelStatus("IA local lista · sin conexión");
 }catch(err){
  $("#thinkingMessage")?.remove();const msg=err?.message||"";
  const friendly="No pude generar una respuesta. "+(msg.toLowerCase().includes("memory")?"Tu equipo puede quedarse corto de memoria; cierra otras pestañas e inténtalo otra vez.":"Comprueba tu conexión para descargar el modelo y vuelve a intentarlo.");
  bucket.push({role:"assistant",text:friendly,at:Date.now()});persist();renderMessages();
 }finally{sending=false;send.disabled=false;input.disabled=false;input.focus()}
}
$("#chatForm").addEventListener("submit",e=>{e.preventDefault();const input=$("#chatInput"),text=input.value.trim();if(!text||sending)return;input.value="";input.style.height="auto";sendChatMessage(text)});

$("#chatInput").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("#chatForm").requestSubmit()}});
$("#chatInput").addEventListener("input",e=>{e.target.style.height="auto";e.target.style.height=Math.min(e.target.scrollHeight,130)+"px"});
$("#saveChatNote").addEventListener("click",()=>{const text=prompt("¿Qué quieres conservar de esta charla?");if(!text?.trim())return;const memory={text:text.trim(),at:Date.now(),projectId:chatProjectId==="all"?null:chatProjectId};if(memory.projectId)getProject(memory.projectId)?.notes.unshift(memory);else state.memories.unshift(memory);persist();alert("Quedó guardado en tus recuerdos.");});
function openDialog(){$("#projectDialog").showModal();$("#projectName").focus()}
$("#newProject").addEventListener("click",openDialog);$("#newProjectSide").addEventListener("click",openDialog);$("#closeDialog").addEventListener("click",()=>$("#projectDialog").close());$("#cancelProject").addEventListener("click",()=>$("#projectDialog").close());
$("#projectForm").addEventListener("submit",e=>{e.preventDefault();const name=$("#projectName").value.trim();if(!name)return;const p={id:crypto.randomUUID?crypto.randomUUID():String(Date.now()),name,description:$("#projectDesc").value.trim(),createdAt:Date.now(),notes:[],tasks:[],messages:[]};state.projects.unshift(p);persist();$("#projectForm").reset();$("#projectDialog").close();renderProjects();openProject(p.id)});
function renderProjects(){const list=$("#projectList"),cards=$("#projectCards");list.innerHTML=state.projects.map(p=>'<button class="project-link" data-open="'+safe(p.id)+'"><span>✳</span>'+safe(p.name)+'</button>').join("");$("#projectCount").textContent=state.projects.length;cards.innerHTML=state.projects.length?state.projects.map((p,i)=>'<article class="project-card" data-open="'+safe(p.id)+'"><span class="card-pin">⌁</span><div class="card-symbol">'+["✳","☾","◇","✿"][i%4]+'</div><h3>'+safe(p.name)+'</h3><p>'+safe(p.description||"Una idea que está esperando tomar forma.")+'</p><div class="card-meta">'+p.notes.length+' NOTAS · '+p.messages.length+' MENSAJES · '+p.tasks.length+' PASOS</div></article>').join(""):'<div class="empty-state"><div style="font-size:25px">✳</div><strong>Tu primera idea puede empezar aquí.</strong>Un proyecto no necesita estar perfectamente pensado para existir.</div>';$$("[data-open]").forEach(el=>el.addEventListener("click",()=>openProject(el.dataset.open)));renderChatPicker()}
function openProject(id){activeProject=getProject(id);if(!activeProject)return;$("#chatView").classList.add("hidden");$("#workView").classList.add("hidden");$("#projectView").classList.remove("hidden");$("#crumbCurrent").textContent=activeProject.name;$("#projectTitle").textContent=activeProject.name;$("#projectDescription").textContent=activeProject.description||"Este espacio es tuyo. Puedes descubrir qué hacer con él sobre la marcha.";activeTab="overview";$$(".project-tab").forEach(b=>b.classList.toggle("active",b.dataset.tab===activeTab));renderProjectPanel()}
$("#backToWork").addEventListener("click",()=>{activeProject=null;setMode("work")});
$("#talkProject").addEventListener("click",()=>{if(!activeProject)return;chatProjectId=activeProject.id;renderChatPicker();renderMessages();setMode("chat")});
$$(".project-tab").forEach(b=>b.addEventListener("click",()=>{activeTab=b.dataset.tab;$$(".project-tab").forEach(x=>x.classList.toggle("active",x===b));renderProjectPanel()}));
function renderProjectPanel(){if(!activeProject)return;const p=activeProject;$$(".project-panel").forEach(x=>x.classList.add("hidden"));const host=$("#project"+activeTab[0].toUpperCase()+activeTab.slice(1));host.classList.remove("hidden");
if(activeTab==="overview"){const latest=[...p.notes.map(n=>({text:n.text,at:n.at,kind:"Nota"})),...p.messages.map(m=>({text:m.text,at:m.at,kind:"Conversación"}))].sort((a,b)=>b.at-a.at).slice(0,3);host.innerHTML='<div class="panel-card"><h3>Donde está la idea ahora</h3><p>'+safe(p.description||"Todavía no has escrito una descripción.")+'</p></div><div class="panel-card"><h3>Lo que ya vive aquí</h3><p>✎ '+p.notes.length+' recuerdos · ☁ '+p.messages.length+' mensajes · ✓ '+p.tasks.filter(t=>t.done).length+'/'+p.tasks.length+' pasos completados</p></div><div class="panel-card"><h3>Hilo reciente</h3>'+(latest.length?latest.map(x=>'<div class="recent-memory"><small>'+x.kind+' · '+dateLabel(x.at)+'</small><p>'+safe(x.text.slice(0,220))+'</p></div>').join(""):'<p>Cuando conversemos o guardes notas, aquí aparecerá el hilo de este proyecto.</p>')+'</div>'}
if(activeTab==="notes"){host.innerHTML='<div class="panel-card"><h3>Memoria de este proyecto</h3><p>Guarda decisiones, ideas y detalles que quieras que sigan aquí.</p><form class="note-form" id="noteForm"><textarea id="noteText" rows="2" placeholder="Una idea que merece quedarse..." required></textarea><button>Guardar</button></form></div><div>'+(p.notes.length?p.notes.map(n=>'<div class="note-item"><span>'+safe(n.text)+'</span><small>'+dateLabel(n.at)+'</small></div>').join(""):'<div class="empty-state">Todavía no hay recuerdos en este rincón.</div>')+'</div>';$("#noteForm").addEventListener("submit",e=>{e.preventDefault();const text=$("#noteText").value.trim();if(!text)return;p.notes.unshift({text,at:Date.now()});persist();renderProjects();renderProjectPanel()})}
if(activeTab==="tasks"){host.innerHTML='<div class="panel-card"><h3>Un paso a la vez</h3><p>Convierte una idea grande en pequeñas cosas que sí puedes hacer.</p><form class="task-form" id="taskForm"><input id="taskText" placeholder="¿Qué toca hacer?" required><button>＋ Añadir</button></form></div><div>'+(p.tasks.length?p.tasks.map((t,i)=>'<div class="task-item '+(t.done?"done":"")+'"><label><input type="checkbox" data-task="'+i+'" '+(t.done?"checked":"")+'><span>'+safe(t.text)+'</span></label><button data-delete-task="'+i+'" aria-label="Eliminar paso" style="border:0;background:none;color:#b88c83;cursor:pointer">×</button></div>').join(""):'<div class="empty-state">Los pasos pequeños también cuentan.</div>')+'</div>'}
const tf=$("#taskForm");if(tf)tf.addEventListener("submit",e=>{e.preventDefault();const text=$("#taskText").value.trim();if(!text)return;p.tasks.push({text,done:false,at:Date.now()});persist();renderProjects();renderProjectPanel()});$$("[data-task]").forEach(el=>el.addEventListener("change",()=>{p.tasks[Number(el.dataset.task)].done=el.checked;persist();renderProjects();renderProjectPanel()}));$$("[data-delete-task]").forEach(el=>el.addEventListener("click",()=>{p.tasks.splice(Number(el.dataset.deleteTask),1);persist();renderProjects();renderProjectPanel()}))}
$("#exportData").addEventListener("click",()=>{const blob=new Blob([JSON.stringify(state,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="la-mis-datos.json";a.click();URL.revokeObjectURL(url)});
$("#importData").addEventListener("change",async e=>{const file=e.target.files[0];if(!file)return;try{const data=JSON.parse(await file.text());if(!Array.isArray(data.projects)||!Array.isArray(data.messages))throw Error("Formato no válido");if(!confirm("Importar reemplazará los datos guardados en este navegador. ¿Continuar?"))return;state={...initial,...data};state.projects=state.projects.map(p=>({...p,notes:p.notes||[],tasks:p.tasks||[],messages:p.messages||[]}));persist();renderProjects();renderMessages();alert("Datos importados.")}catch{alert("No pude leer ese archivo de respaldo.")}e.target.value=""});
renderProjects();renderMessages();
