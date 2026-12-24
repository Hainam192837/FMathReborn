/** The code editor: Monaco in the colours of the theme, with suggestions for the languages students use most. */

import { app, bus, codeFonts, isDark, language } from './state.js';

let loading;

/** Monaco is large, so it is loaded when the first editor opens. */
export function loadMonaco() {
  loading ??= new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'vendor/vs/loader.js';
    script.onerror = reject;
    script.onload = () => {
      window.require.config({ paths: { vs: new URL('vendor/vs', document.baseURI).href } });
      window.require(['vs/editor/editor.main'], () => resolve(setUp(window.monaco)), reject);
    };
    document.head.append(script);
  });
  return loading;
}

const MONACO_LANGUAGES = { 'C++': 'cpp', C: 'c', Python: 'python', Pascal: 'pascal', Java: 'java', Go: 'go', Rust: 'rust', Kotlin: 'kotlin', Perl: 'perl' };
export const monacoLanguage = (key) => MONACO_LANGUAGES[language(key).common_name] ?? 'plaintext';

function parse(colour) {
  const probe = document.createElement('span');
  probe.style.color = colour;
  document.body.append(probe);
  const [red, green, blue, alpha = 1] = getComputedStyle(probe).color.match(/[\d.]+/g).map(Number);
  probe.remove();
  return [red, green, blue, alpha];
}

/** A colour of the theme as #rrggbb. Monaco knows no transparency, so it is laid over the background. */
function colour(name, under = null) {
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const [red, green, blue, alpha] = parse(value || '#808080');
  const base = under ? parse(under) : [0, 0, 0, 1];
  const mix = (top, bottom) => Math.round(top * alpha + bottom * (1 - alpha));
  return `#${[mix(red, base[0]), mix(green, base[1]), mix(blue, base[2])].map((part) => part.toString(16).padStart(2, '0')).join('')}`;
}

function paint(monaco) {
  const bg = colour('--bg');
  const panel = colour('--panel', bg);
  const on = (name) => colour(name, panel);
  const rule = (token, name, fontStyle = '') => ({ token, foreground: on(name).slice(1), fontStyle });
  monaco.editor.defineTheme('fmath', {
    base: isDark() ? 'vs-dark' : 'vs',
    inherit: true,
    rules: [
      { token: '', foreground: on('--text').slice(1), background: panel.slice(1) },
      rule('comment', '--text-muted', 'italic'),
      rule('keyword', '--code-keyword'),
      rule('string', '--code-string'),
      rule('number', '--code-number'),
      rule('type', '--code-type'),
      rule('predefined', '--code-function'),
      rule('delimiter', '--text-secondary'),
      rule('operator', '--text-secondary'),
      rule('annotation', '--code-function'),
    ],
    colors: {
      'editor.background': panel,
      'editor.foreground': on('--text'),
      'editorLineNumber.foreground': on('--border-strong'),
      'editorLineNumber.activeForeground': on('--text-secondary'),
      'editor.lineHighlightBackground': on('--panel-elevated'),
      'editor.lineHighlightBorder': '#00000000',
      'editor.selectionBackground': `${on('--accent')}40`,
      'editor.inactiveSelectionBackground': `${on('--accent')}22`,
      'editorCursor.foreground': on('--accent'),
      'editorIndentGuide.background1': on('--border'),
      'editorIndentGuide.activeBackground1': on('--border-strong'),
      'editorWidget.background': on('--panel-elevated'),
      'editorWidget.border': on('--border-strong'),
      'editorSuggestWidget.selectedBackground': on('--accent-soft'),
      'editorSuggestWidget.selectedForeground': on('--text'),
      'editorSuggestWidget.highlightForeground': on('--accent'),
      'editorBracketHighlight.foreground1': on('--text-secondary'),
      'editorBracketHighlight.foreground2': on('--accent'),
      'editorBracketHighlight.foreground3': on('--code-type'),
      'editorBracketHighlight.unexpectedBracket.foreground': on('--danger'),
      'editorError.foreground': on('--danger'),
      'editorWarning.foreground': on('--warning'),
      'input.background': panel,
      'input.border': on('--border-strong'),
      focusBorder: on('--accent'),
      'scrollbarSlider.background': `${on('--text-muted')}40`,
      'scrollbarSlider.hoverBackground': `${on('--text-muted')}70`,
      'scrollbarSlider.activeBackground': `${on('--text-muted')}90`,
    },
  });
  monaco.editor.setTheme('fmath');
}

const CPP_WORDS =
  'vector string map set multiset multimap unordered_map unordered_set pair tuple queue deque stack priority_queue bitset array ' +
  'sort stable_sort reverse unique lower_bound upper_bound binary_search next_permutation prev_permutation accumulate ' +
  'max_element min_element max min swap abs gcd lcm __gcd __lg __builtin_popcount __builtin_popcountll fill memset iota ' +
  'push_back pop_back emplace_back push pop top front back insert erase find count size empty clear resize assign begin end ' +
  'rbegin rend first second make_pair make_tuple tie getline to_string stoi stoll substr length cin cout endl fixed ' +
  'setprecision long long int64_t uint64_t INT_MAX LLONG_MAX sqrt sqrtl pow floor ceil round rand srand mt19937 greater less';
const PYTHON_WORDS =
  'input print range len list dict set tuple int str float map filter zip enumerate sorted reversed sum min max abs pow divmod ' +
  'append extend insert remove pop index count sort reverse join split strip replace find format items keys values ' +
  'collections defaultdict Counter deque heapq heappush heappop bisect_left bisect_right math gcd lcm isqrt sqrt inf ' +
  'itertools permutations combinations product accumulate functools lru_cache sys stdin readline setrecursionlimit';

/** [prefix, what it is, text with stops for the cursor] */
const SNIPPETS = {
  cpp: [
    ['main', 'Khung chương trình', '#include <bits/stdc++.h>\n\nusing namespace std;\n\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n\n    $0\n    return 0;\n}'],
    ['fastio', 'Đọc ghi nhanh', 'ios::sync_with_stdio(false);\ncin.tie(nullptr);\n'],
    ['fori', 'Lặp từ 0 đến n - 1', 'for (int ${1:i} = 0; $1 < ${2:n}; $1++) {\n    $0\n}'],
    ['for1', 'Lặp từ 1 đến n', 'for (int ${1:i} = 1; $1 <= ${2:n}; $1++) {\n    $0\n}'],
    ['ford', 'Lặp ngược từ n về 1', 'for (int ${1:i} = ${2:n}; $1 >= 1; $1--) {\n    $0\n}'],
    ['fora', 'Duyệt từng phần tử', 'for (auto ${1:&x} : ${2:a}) {\n    $0\n}'],
    ['veci', 'Đọc một dãy số', 'int ${1:n};\ncin >> $1;\nvector<int> ${2:a}($1);\nfor (int &x : $2) cin >> x;\n$0'],
    ['ll', 'Kiểu long long', 'long long '],
  ],
  python: [
    ['readint', 'Đọc một số', '${1:n} = int(input())\n$0'],
    ['readints', 'Đọc nhiều số trên một dòng', '${1:n, m} = map(int, input().split())\n$0'],
    ['readlist', 'Đọc một dãy số', '${1:a} = list(map(int, input().split()))\n$0'],
    ['fastio', 'Đọc nhanh', 'import sys\ninput = sys.stdin.readline\n$0'],
    ['fori', 'Lặp từ 0 đến n - 1', 'for ${1:i} in range(${2:n}):\n    $0'],
  ],
};

function suggest(monaco, id, words) {
  const { CompletionItemKind: Kind, CompletionItemInsertTextRule: Rule } = monaco.languages;
  monaco.languages.registerCompletionItemProvider(id, {
    provideCompletionItems(model, position) {
      const word = model.getWordUntilPosition(position);
      const range = new monaco.Range(position.lineNumber, word.startColumn, position.lineNumber, word.endColumn);
      const known = [...new Set(words.split(' '))].map((label) => ({ label, kind: Kind.Function, insertText: label, range }));
      const snippets = SNIPPETS[id].map(([label, detail, insertText]) => ({
        label, detail, insertText, range, kind: Kind.Snippet, insertTextRules: Rule.InsertAsSnippet, sortText: `0${label}`,
      }));
      return { suggestions: [...snippets, ...known] };
    },
  });
}

function setUp(monaco) {
  suggest(monaco, 'cpp', CPP_WORDS);
  suggest(monaco, 'python', PYTHON_WORDS);
  paint(monaco);
  bus.addEventListener('look', () => paint(monaco));
  document.fonts.load('15px "JetBrains Mono"').then(() => monaco.editor.remeasureFonts());
  return monaco;
}

const options = () => ({ fontFamily: codeFonts(), fontSize: app.settings.fontSize, tabSize: app.settings.tabSize });

export async function createEditor(place, extra = {}) {
  const monaco = await loadMonaco();
  const editor = monaco.editor.create(place, {
    model: null,
    theme: 'fmath',
    automaticLayout: true,
    fontLigatures: false,
    lineHeight: 1.6,
    padding: { top: 12, bottom: 12 },
    minimap: { enabled: false },
    scrollBeyondLastLine: false,
    smoothScrolling: true,
    renderLineHighlight: 'line',
    lineNumbersMinChars: 3,
    fixedOverflowWidgets: true,
    overviewRulerLanes: 0,
    occurrencesHighlight: 'off',
    stickyScroll: { enabled: false },
    unicodeHighlight: { ambiguousCharacters: false },
    wordBasedSuggestions: 'currentDocument',
    scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10, useShadows: false },
    ...options(),
    ...extra,
  });
  const update = () => {
    editor.updateOptions(options());
    monaco.editor.remeasureFonts();
  };
  bus.addEventListener('editor', update);
  editor.onDidDispose(() => bus.removeEventListener('editor', update));
  return { monaco, editor };
}

/** Where a compiler or Python says that the mistake is: [{line, column, message, isError}] */
export function readMistakes(text) {
  const found = [];
  for (const line of text.split('\n')) {
    const compiler = line.match(/^(?:.*[/\\])?[\w$]+\.(?:cpp|c|pas|java|go|rs)[:(](\d+)[:,]?(\d+)?\)?:?\s*(.*)$/);
    if (compiler) {
      const [, row, column, message] = compiler;
      const isError = !/^(warning|note|hint)\b/i.test(message);
      if (!/^note\b/i.test(message)) found.push({ line: Number(row), column: Number(column ?? 1), message, isError });
    }
  }
  if (!found.length) {
    const python = [...text.matchAll(/File ".*bai\.py", line (\d+)/g)].at(-1);
    const reason = text.trim().split('\n').at(-1);
    if (python) found.push({ line: Number(python[1]), column: 1, message: reason, isError: true });
  }
  return found.slice(0, 50);
}

export function markMistakes(monaco, model, mistakes) {
  monaco.editor.setModelMarkers(
    model,
    'fmath',
    mistakes
      .filter(({ line }) => line >= 1 && line <= model.getLineCount())
      .map(({ line, column, message, isError }) => ({
        startLineNumber: line,
        startColumn: Math.min(column, model.getLineMaxColumn(line)),
        endLineNumber: line,
        endColumn: model.getLineMaxColumn(line),
        message,
        severity: isError ? monaco.MarkerSeverity.Error : monaco.MarkerSeverity.Warning,
      })),
  );
}
