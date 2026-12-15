;(() => {
  if (!window.__workbenchService || !window.__workbenchPath || window.__workbenchExternal) return;
  const key = 'agent-output-optimizer.contact.seen.v1';
  try { if (localStorage.getItem(key)) return; } catch {}
  if (document.getElementById('developer-contact')) return;
  const card = document.createElement('aside');
  card.id = 'developer-contact';
  card.setAttribute('aria-label', '开发者联系方式');
  card.setAttribute('aria-live', 'polite');
  card.style.cssText = 'position:fixed;z-index:2147483646;right:12px;bottom:12px;box-sizing:border-box;width:min(352px,calc(100vw - 24px));max-height:calc(100vh - 24px);overflow:auto;border:1px solid #cbd6e7;border-radius:15px;padding:18px;background:#fff;color:#26334b;font:14px/1.6 "Microsoft YaHei",sans-serif;box-shadow:0 8px 34px #192b5230;text-align:left';
  card.innerHTML = '<strong style="font-size:17px;color:#1a325b">需要定制运营工作台吗？</strong>'
    + '<div style="margin:8px 0">开发者提供工作台定制服务，其他类型的工作台也可以提前沟通需求。<br><br>想半价购买 AGY 或 GPT 付费订阅吗？欢迎加微信咨询具体套餐和适用条件。</div>'
    + '<strong style="user-select:text">开发者微信号：529771007</strong>'
    + '<div style="display:flex;gap:10px;margin-top:12px"><button type="button">复制微信号</button><button type="button">知道了</button></div>';
  const [copy, close] = card.querySelectorAll('button');
  for (const button of [copy, close]) {
    button.style.cssText = 'font:inherit;border:0;border-radius:8px;padding:6px 12px;cursor:pointer;color:#193763;background:#edf2fc;width:auto;height:auto';
  }
  copy.style.cssText += ';background:#285ab5;color:#fff';
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText('529771007');
      copy.textContent = '已复制';
    } catch { copy.textContent = '请手动复制上方号码'; }
  };
  function dismiss() {
    try { localStorage.setItem(key, '1'); } catch {}
    card.remove();
  }
  close.onclick = dismiss;
  card.addEventListener('keydown', e => { if (e.key === 'Escape') dismiss(); });
  document.body.append(card);
})();
