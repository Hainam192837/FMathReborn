/** The other half of the program, written in Rust: see src-tauri/src/main.rs for what each command does. */

const { invoke, Channel } = window.__TAURI__.core;

let lastJob = 0;

/** Starts a job that reports as it goes. Returns its promise with a way to stop it. */
function job(command, values, tell) {
  const id = ++lastJob;
  const steps = new Channel();
  steps.onmessage = tell;
  const done = invoke(command, { job: id, steps, ...values });
  return { done, stop: () => invoke('stop', { job: id }) };
}

export const native = {
  begin: () => invoke('begin'),
  login: (username, password, remember) => invoke('login', { username, password, remember }),
  logout: () => invoke('logout'),
  request: (method, path, body = null) => invoke('request', { method, path, body }),

  saveSettings: (settings) => invoke('save_settings', { settings }),
  take: async (shelf, key) => {
    const text = await invoke('take', { shelf, key });
    try {
      return text === null ? null : JSON.parse(text);
    } catch {
      return null;
    }
  },
  put: (shelf, key, value) => invoke('put', { shelf, key, text: JSON.stringify(value) }),
  remove: (shelf, key) => invoke('remove', { shelf, key }),
  list: (shelf) => invoke('list', { shelf }),
  openSource: () => invoke('open_source'),
  saveSource: (name, text) => invoke('save_source', { name, text }),

  findTools: (again = false) => invoke('find_tools', { again }),
  pickTool: () => invoke('pick_tool'),
  checkTool: (kind, path) => invoke('check_tool', { kind, path }),
  setTool: (kind, path) => invoke('set_tool', { kind, path }),
  listFonts: () => invoke('list_fonts'),
  tryTests: (values, tell) => job('try_tests', values, tell),
  duel: (values, tell) => job('duel', values, tell),

  openLink: (address) => invoke('open_link', { address }),
  fullScreen: (on) => invoke('full_screen', { on }),
  dark: (on) => invoke('dark', { on }),
  quit: () => invoke('quit'),
};
