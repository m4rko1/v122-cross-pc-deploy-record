// 在已登录的 miora.design 页面上下文（CDP Runtime.evaluate, awaitPromise:true）执行的实测代码片段。
// 注意：localStorage.authToken 在完成完整登录并跳转到业务页后存在；
// 但首页视频未加载完时 document.readyState 长期为 'interactive'，不要等 readyState==='complete'。

// 1) 查询积分余额（可用余额 = totalAmount - usedAmount）与新手任务看板
export async function queryCreditAndBoard() {
  const tok = localStorage.getItem('authToken');
  const h = {
    'Authorization': 'Bearer ' + tok,
    'x-Source': 'web',
    'X-Product': 'miora',
    'Content-Type': 'application/json',
  };
  const creditR = await fetch('/api/miora-billing/credit', { method: 'POST', headers: h, body: '{}' });
  const credit = await creditR.json();
  const boardR = await fetch(
    '/api/miora-growth/tasks?activityId=1&placements=daily_card,newbie_board,other_tasks',
    { headers: h }
  );
  const board = await boardR.json();
  return { creditStatus: creditR.status, credit: credit.data, boardStatus: boardR.status, board };
}

// 2) 查询 3D 资产列表（type 枚举坑：不能用 'model'，要用 'textured,white_model'）
export async function list3DAssets() {
  const tok = localStorage.getItem('authToken');
  const r = await fetch('/api/ai/y3/asset-list?type=textured,white_model&order=TimeDESC', {
    headers: { 'Authorization': 'Bearer ' + tok },
  });
  return (await r.json()).data; // { running: [...jobId...], assets: [{ id, jobId, outputFiles:{glb,obj}, thumbnailKey, thumbnailUrl }] }
}

// 3) 获取 GLB / OBJ 真实下载 URL（坑：/api/ai/ai-3d-generator/output-files 只返回格式映射，不返回签名 URL）
// 注意：下面的静态 chunk hash 对应 release/1.66.0:aa1e511d，前端发版后 hash 变化时需从页面已加载资源里找新的 use-credit-store-*.js
export async function getAssetSignedUrls(asset) {
  const mod = await import('https://static.d.gtimg.com/miora/aa1e511d/assets/js/use-credit-store-sZKDtbUG.js');
  const cos = mod.i?.cosClient || mod.i;
  return {
    glb: await cos.getSignedUrl(asset.outputFiles.glb),
    obj: asset.outputFiles.obj ? await cos.getSignedUrl(asset.outputFiles.obj) : null,
    thumb: asset.thumbnailUrl || await cos.getSignedUrl(asset.thumbnailKey),
  };
}
