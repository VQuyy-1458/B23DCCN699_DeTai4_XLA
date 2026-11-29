(() => {
  const panel = el('lab'), mode = el('lab-mode'), locator = el('locator');
  const marker = el('lab-box'), output = el('lab-output'), status = el('lab-status');
  let x = .5, y = .5, delay, active;
  const fmt = value => value == null ? '—' : value.toLocaleString('vi-VN', {maximumFractionDigits: 2});

  function refreshLab() {
    clearTimeout(delay);
    active?.abort();
    output.hidden = marker.hidden = true;
    if (!panel.open) return;
    const simulated = mode.value === 'phantom';
    const map = simulated ? '/lab/phantom' : el('original').getAttribute('src');
    locator.hidden = !map;
    if (!map) { status.textContent = 'Hãy mở một ảnh để chọn vùng.'; return; }
    if (el('lab-map').getAttribute('src') !== map) el('lab-map').src = map;
    const data = new FormData();
    if (!simulated && source) data.append('image', source, source.name);
    for (const [key, value] of Object.entries({mode:mode.value, x, y, size:el('lab-size').value,
      style:el('style').value, sigma:el('sigma').value, strength:el('strength').value/100})) data.set(key, value);
    active = new AbortController();
    const signal = active.signal;
    status.textContent = 'Đang phân tích vùng ảnh…';
    delay = setTimeout(async () => {
      try {
        const response = await fetch('/lab', {method:'POST', body:data, signal});
        if (!response.ok) throw Error((await response.json().catch(() => ({}))).error || 'Không thể phân tích ảnh.');
        const result = await response.json();
        if (signal.aborted) return;
        const [left, top, w, h] = result.roi, [fw, fh] = result.full;
        Object.assign(marker.style, {left:100*left/fw+'%', top:100*top/fh+'%', width:100*w/fw+'%', height:100*h/fh+'%'});
        for (const [key, encoded] of Object.entries(result.images)) el('lab-'+key).src = 'data:image/png;base64,'+encoded;
        el('lab-values').replaceChildren();
        for (const [key, name] of [['input','Ảnh gốc'], ['gauss','Gaussian'], ['bilat','Bilateral']]) {
          const row = el('lab-values').insertRow();
          const label = document.createElement('th');
          label.scope = 'row'; label.textContent = name; row.append(label);
          const score = result.scores[key];
          for (const value of [score?.noise, score?.contrast, result.times[key]]) row.insertCell().textContent = fmt(value);
        }
        const info = simulated
          ? 'Trên thang 0–255, nhiễu là độ lệch chuẩn sai số ở vùng phẳng. Tương phản là chênh lệch sáng trung bình qua các cặp điểm nằm hai phía biên chuẩn. Dấu — xuất hiện khi vùng chọn thiếu điểm đo.'
          : 'Chọn phantom có nhiễu cố định để đo nhiễu và tương phản so với ảnh chuẩn.';
        el('lab-note').textContent = info + ' Thời gian tính riêng mỗi bộ lọc trên vùng ' + result.tile.join(' × ') + ' px gồm cả lề.';
        status.textContent = 'Vùng ' + w + ' × ' + h + ' px tại (' + left + ', ' + top + ') trên ảnh ' + fw + ' × ' + fh + ' px.';
        marker.hidden = output.hidden = false;
      } catch (e) { if (!signal.aborted) status.textContent = e.message; }
    }, 180);
  }

  locator.addEventListener('click', e => {
    if (!e.detail) return;
    const rect = locator.getBoundingClientRect();
    x = (e.clientX - rect.left)/rect.width; y = (e.clientY - rect.top)/rect.height;
    refreshLab();
  });
  locator.addEventListener('keydown', e => {
    const step = {ArrowLeft:[-.05,0],ArrowRight:[.05,0],ArrowUp:[0,-.05],ArrowDown:[0,.05]}[e.key];
    if (!step) return;
    e.preventDefault();
    x = Math.max(0, Math.min(1, x + step[0])); y = Math.max(0, Math.min(1, y + step[1]));
    refreshLab();
  });
  mode.onchange = () => { x = y = .5; refreshLab(); };
  el('lab-size').onchange = refreshLab;
  for (const key of ['sigma','style','strength']) el(key).addEventListener('input', refreshLab);
  panel.addEventListener('toggle', refreshLab);
  new MutationObserver(() => {
    if (mode.value === 'current') { x = y = .5; refreshLab(); }
  }).observe(el('original'), {attributes:true, attributeFilter:['src']});
})();
