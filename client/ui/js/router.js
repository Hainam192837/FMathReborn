/** Moves between the pages. A page is a function that fills a place and may return what to do when it is left. */

const pages = new Map();
const trail = [];
let current = null;
let drawFrame = () => {};

export const register = (name, page) => pages.set(name, page);
export const onDraw = (draw) => { drawFrame = draw; };
export const here = () => current;

export async function go(name, params = {}, { replace = false } = {}) {
  const last = current;
  const visit = { name, params, leave: null };
  current = visit;
  if (last && !replace && (last.name !== name || JSON.stringify(last.params) !== JSON.stringify(params))) {
    trail.push({ name: last.name, params: last.params });
    if (trail.length > 50) trail.shift();
  }
  // Drafts are saved here, before the next page may read them
  await last?.leave?.();
  if (current !== visit) return;

  const place = drawFrame(visit);
  const leave = await pages.get(name)(place, params);
  if (current === visit) visit.leave = leave ?? null;
  else await leave?.();
}

export function back(otherwise = 'problems') {
  const last = trail.pop();
  return go(last?.name ?? otherwise, last?.params ?? {}, { replace: true });
}

/** Forgets the way here, for example after logging out. */
export const forgetTrail = () => trail.splice(0);

/** Lets the page that is open save its work. */
export const settle = () => current?.leave?.();
