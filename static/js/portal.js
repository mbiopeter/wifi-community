(() => {
  const dialog = document.querySelector('#pay-dialog');
  const form = document.querySelector('#pay-form');
  let pollTimer = null;
  document.querySelectorAll('.choose').forEach(button => button.addEventListener('click', () => {
    document.querySelector('#dialog-title').textContent = button.dataset.name;
    document.querySelector('#dialog-price').textContent = `KES ${button.dataset.price}`;
    document.querySelector('#dialog-detail').textContent = `${button.dataset.duration} · ${button.dataset.devices} device(s)`;
    document.querySelector('#package-id').value = button.dataset.package;
    document.querySelector('#success').hidden = true; form.hidden = false;
    document.querySelector('#pay-message').textContent = '';
    dialog.showModal();
  }));
  const message = (el, text, type='') => { el.textContent = text; el.className = `message ${type}`; };
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const button = document.querySelector('#pay-button'); button.disabled = true; button.textContent = 'Sending request…';
    try {
      const response = await fetch('/api/payments', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({package_id:document.querySelector('#package-id').value,phone:document.querySelector('#phone').value})});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Payment request failed');
      message(document.querySelector('#pay-message'), data.message || 'Payment prompt sent. Approve it on your phone.', 'ok');
      pollTimer = setInterval(() => poll(data.reference), 10000); setTimeout(() => { clearInterval(pollTimer); pollTimer=null; }, 190000);
    } catch (error) { message(document.querySelector('#pay-message'), error.message, 'error'); }
    finally { button.disabled=false; button.innerHTML='Send payment prompt <b>→</b>'; }
  });
  async function poll(reference) {
    try {
      const response = await fetch(`/api/payments/${encodeURIComponent(reference)}`); const data = await response.json();
      if (data.status === 'success' && data.code) {
        clearInterval(pollTimer); pollTimer=null; form.hidden=true;
        const expires = new Intl.DateTimeFormat(undefined,{timeZone:'Africa/Nairobi',dateStyle:'medium',timeStyle:'short'}).format(new Date(data.expires_at));
        document.querySelector('#success-detail').textContent = `${data.package_name} · valid until ${expires}`;
        const code = document.querySelector('#success-code'); code.textContent=data.code; code.onclick=async()=>{await navigator.clipboard.writeText(data.code);toast('Code copied');};
        document.querySelector('#success').hidden=false;
      } else if (['failed','cancelled','abandoned','expired'].includes(data.status)) { clearInterval(pollTimer); pollTimer=null; message(document.querySelector('#pay-message'), `Payment ${data.status}. No internet access has been granted.`, 'error'); }
      else message(document.querySelector('#pay-message'), 'Waiting for M-Pesa approval…');
    } catch { message(document.querySelector('#pay-message'), 'Waiting for payment confirmation…'); }
  }
  document.querySelector('#done').addEventListener('click',()=>dialog.close());
  document.querySelector('#reconnect-form').addEventListener('submit',async event=>{
    event.preventDefault(); const el=document.querySelector('#reconnect-message');
    try { const response=await fetch('/api/reconnect',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:document.querySelector('#code').value,mac:new URLSearchParams(location.search).get('mac')||''})}); const data=await response.json(); if(!response.ok) throw new Error(data.error); message(el,data.message||'Connected. Enjoy your session.','ok'); }
    catch(error){message(el,error.message||'Network authorization failed. Please try again.','error');}
  });
  function toast(text){const el=document.querySelector('#toast');el.textContent=text;el.classList.add('show');setTimeout(()=>el.classList.remove('show'),1500);}
})();
