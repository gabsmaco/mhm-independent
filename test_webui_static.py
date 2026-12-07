"""Static guards for the web UI assets (no browser/Node available in CI here): structure, ids, XSS-prone APIs."""
import re, unittest
from pathlib import Path

STATIC = Path(__file__).resolve().parent / 'webui' / 'static'
JS = (STATIC / 'app.js').read_text(encoding='utf-8'); HTML = (STATIC / 'index.html').read_text(encoding='utf-8'); CSS = (STATIC / 'app.css').read_text(encoding='utf-8')

def balanced(src):
    pairs = {')': '(', ']': '[', '}': '{'}; st = []; i = 0; q = None
    while i < len(src):
        ch = src[i]
        if q:
            if ch == '\\': i += 2; continue
            if ch == q: q = None
            elif ch == '\n': return False
        elif src.startswith('//', i): i = src.index('\n', i); continue
        elif src.startswith('/*', i): i = src.index('*/', i) + 2; continue
        elif ch in '\'"`': q = ch
        elif ch in '([{': st.append(ch)
        elif ch in ')]}':
            if not st or st.pop() != pairs[ch]: return False
        i += 1
    return not st and q is None

class Static(unittest.TestCase):
    def test_js_brackets_balanced(self): self.assertTrue(balanced(JS))
    def test_no_dangerous_sinks(self):
        code = re.sub(r'//[^\n]*', '', JS)
        for bad in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'setTimeout("', "setTimeout('"): self.assertNotIn(bad, code)
    def test_ids_used_by_js_exist_in_html(self):
        for i in set(re.findall(r"\$\('([\w-]+)'\)", JS)): self.assertIn(f'id="{i}"', HTML, i)
    def test_html_has_no_inline_script_style_or_external_urls(self):
        self.assertNotRegex(HTML, r'<script(?![^>]*\bsrc=)'); self.assertNotIn('style="', HTML); self.assertNotIn('onclick', HTML)
        for blob in (HTML, JS, CSS): self.assertNotRegex(blob, r'https?://(?!127\.0\.0\.1)')
    def test_accessibility_basics(self):
        self.assertIn('lang="pt-BR"', HTML); self.assertIn('name="viewport"', HTML); self.assertIn('class="skip"', HTML)
        self.assertEqual(len(re.findall(r'<canvas[^>]*tabindex="0"[^>]*aria-label=', HTML)), 3)
        self.assertIn(':focus-visible', CSS); self.assertIn('prefers-reduced-motion', CSS); self.assertIn('[data-theme=dark]', CSS)
    def test_origin_is_always_visible(self): self.assertIn('id="origin"', HTML); self.assertIn('NÃO VERIFICADA', JS); self.assertIn('SINTÉTICOS', JS)
    def test_alarm_state_not_colour_only(self): self.assertIn('rect(', JS); self.assertIn('arc(', JS); self.assertIn('closePath', JS)

if __name__ == '__main__': unittest.main()
