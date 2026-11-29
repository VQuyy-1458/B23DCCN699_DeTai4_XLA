const el = id => document.getElementById(id);
let source, revision = 0, selection = 0, timer, controller;
const urls = {};
function display(id, blob) {
  if (urls[id]) URL.revokeObjectURL(urls[id]);
  urls[id] = URL.createObjectURL(blob);
  el(id).src = urls[id];
}
async function processImage(stage, exporting, signal) {
  const data = new FormData();
  data.append('image', source, source.name);
  for (const key of ['style','sigma']) data.set(key, el(key).value);
  data.set('strength', el('strength').value / 100);
  data.set('stage', stage);
  data.set('format', exporting ? el('format').value : 'PNG');
  data.set('export', exporting ? '1' : '0');
  const res = await fetch('/render', {method:'POST',body:data,signal});
  if (!res.ok) throw Error((await res.json().catch(()=>({}))).error || 'Không thể xử lý tệp ảnh.');
  return res.blob();
}
function refresh() {
  const current = ++revision;
  clearTimeout(timer);
  controller?.abort();
  controller = new AbortController();
  const signal = controller.signal;
  el('power').value = el('strength').value + '%';
  el('blur').value = el('sigma').value;
  el('save').disabled = true;
  if (!source) return;
  el('status').textContent = 'Đang xử lý…';
  timer = setTimeout(async () => {
    try {
      const blob = await processImage(el('stage').value, false, signal);
      if (current !== revision) return;
      display('result',blob);
      el('caption').textContent = el('stage').selectedOptions[0].text;
      el('status').textContent = source.name;
      el('save').disabled = false;
    } catch(e) { if(current === revision) el('status').textContent = e.message; }
  },150);
}
async function choose(file) {
  const id = ++selection;
  source = null; refresh();
  for (const key of ['result','original']) el(key).removeAttribute('src');
  el('status').textContent = 'Đang mở ảnh…';
  try {
    if (!file) {
      const name = el('sample').value + '.png';
      const res = await fetch('/static/' + name);
      if (!res.ok) throw Error('Không mở được ảnh mẫu.');
      file = new File([await res.blob()],name);
    }
    if (id !== selection) return;
    source = file;
    const original = await processImage('original',false);
    if (id !== selection) return;
    display('original',original);refresh();
  } catch(e) { if(id === selection){source=null;refresh();el('status').textContent=e.message;} }
}
el('file').onchange = () => { if(el('file').files[0]) { el('sample').selectedIndex = -1; choose(el('file').files[0]); } };
el('sample').onchange = () => {el('file').value='';choose();};
for(const k of ['strength','sigma','style','stage']) el(k).oninput=refresh;
el('save').onclick=async()=>{
  if(!source)return;
  const name=source.name.replace(/\.[^.]+$/,'')+'-'+el('style').value+(el('format').value==='PNG'?'.png':'.jpg');
  const id=revision;
  el('save').disabled=true;el('status').textContent='Đang xuất ảnh gốc…';
  try{const blob=await processImage('result',true);const a=document.createElement('a');
    a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
    if(id===revision)el('status').textContent='Đã tạo '+name;
  }catch(e){if(id===revision)el('status').textContent=e.message;}
  finally{if(id===revision)el('save').disabled=false;}
};
choose();
