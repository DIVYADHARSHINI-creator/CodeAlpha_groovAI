const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
let selectedGenre = "Ambient";
function go(page){ $$(".page").forEach(p=>p.classList.remove("active-page")); $("#"+page).classList.add("active-page"); $$(".nav").forEach(n=>n.classList.toggle("active",n.dataset.page===page)); window.scrollTo(0,0); }
$$(".nav").forEach(n=>n.addEventListener("click",()=>go(n.dataset.page)));
$$("[data-go]").forEach(n=>n.addEventListener("click",()=>go(n.dataset.go)));
function bars(target,count,min,max){const el=$(target);if(!el)return;el.innerHTML="";for(let i=0;i<count;i++){let b=document.createElement("i");b.style.height=(min+Math.random()*(max-min))+"px";el.appendChild(b)}}
bars("#heroBars",28,12,75);bars("#waveform",54,5,30);
async function refresh(){try{const r=await fetch("/api/status");const d=await r.json();$("#datasetCount").textContent=d.dataset_count;$("#generatedCount").textContent=d.generated_count;$("#modelStatus").textContent=d.model_ready?"Ready":"Not trained";$("#datasetLabel").textContent=d.dataset_count+" files"}catch(e){}}
refresh();
$("#chooseFiles").onclick=()=>$("#midiFiles").click();
$("#midiFiles").onchange=async e=>{if(!e.target.files.length)return;const fd=new FormData();[...e.target.files].forEach(f=>fd.append("files",f));$("#uploadMessage").textContent="Uploading…";try{const r=await fetch("/api/upload",{method:"POST",body:fd});const d=await r.json();$("#uploadMessage").textContent=d.message||d.error;refresh()}catch(err){$("#uploadMessage").textContent="Upload failed. Is the server running?"}};
$("#trainBtn").onclick=async()=>{const b=$("#trainBtn");b.disabled=true;b.textContent="Training…";$("#trainMessage").textContent="Your model is learning note patterns. This may take a few minutes.";try{const r=await fetch("/api/train",{method:"POST"});const d=await r.json();$("#trainMessage").textContent=d.error||`${d.message} ${d.training_sequences} sequences · ${d.unique_events} unique events.`;refresh()}catch(e){$("#trainMessage").textContent="Could not connect to the training server."}finally{b.disabled=false;b.textContent="▶  Train my model"}};
$$(".genre").forEach(g=>g.onclick=()=>{$$(".genre").forEach(x=>x.classList.remove("selected"));g.classList.add("selected");selectedGenre=g.dataset.genre;$("#previewGenre").textContent=selectedGenre+" · AI generated"});
$("#tempo").oninput=e=>$("#tempoValue").textContent=e.target.value;
$("#length").oninput=e=>$("#lengthValue").textContent=e.target.value;
$("#trackName").oninput=e=>$("#previewName").textContent=e.target.value||"Untitled track";
$("#generateBtn").onclick=async()=>{const b=$("#generateBtn");b.disabled=true;b.textContent="Creating your sound…";$("#generateMessage").textContent="The model is composing your sequence.";$("#downloadLink").classList.add("hidden");try{const r=await fetch("/api/generate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:$("#trackName").value,genre:selectedGenre,tempo:+$("#tempo").value,steps:+$("#length").value})});const d=await r.json();if(!r.ok)throw new Error(d.error);$("#generateMessage").textContent=d.message;$("#downloadLink").href="/generated/"+encodeURIComponent(d.file);$("#downloadLink").classList.remove("hidden");bars("#waveform",54,5,30);refresh()}catch(e){$("#generateMessage").textContent=e.message}finally{b.disabled=false;b.textContent="✦  Generate my music"}};
