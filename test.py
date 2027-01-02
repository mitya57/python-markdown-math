#!/usr/bin/env python3

import unittest

from markdown import Markdown

from mdx_math import makeExtension


class MathTestCase(unittest.TestCase):
    def verify(self, mkd_name, html_name, config=None, md=None):
        config = config or {}
        md = md or Markdown(extensions=['mdx_math'], extension_configs={'mdx_math': config})
        with open(f'test_data/{mkd_name}.mkd') as mkd_file:
            mkd = mkd_file.read()
        with open(f'test_data/{html_name}.html') as html_file:
            html = html_file.read()
        self.assertEqual(html, md.convert(mkd) + '\n')

    def r(mkd_name, html_name, **config):
        return lambda self: self.verify(mkd_name, html_name, config=config)

    test_inline_latex = r('inline_latex', 'inline')
    test_inline_latex_escaped = r('inline_latex_escaped', 'inline_latex_escaped')
    test_inline_latex_preview = r('inline_latex', 'inline_preview', add_preview=True)
    test_inline_tex = r('inline_tex', 'inline', enable_dollar_delimiter=True)
    test_inline_tex_disabled = r('inline_tex', 'inline_tex_disabled')
    test_inline_tex_escaped = r('inline_tex_escaped', 'inline_tex_escaped', enable_dollar_delimiter=True)
    test_inline_inside_code = r('inline_latex_inside_code', 'inline_latex_inside_code')
    test_inline_inside_standalone = r('inline_inside_standalone', 'inline_inside_standalone')
    test_inline_gitlab = r('inline_gitlab', 'inline', use_gitlab_delimiters=True)
    test_standalone_latex = r('standalone_latex', 'standalone')
    test_standalone_latex_escaped = r('standalone_latex_escaped', 'standalone_latex_escaped')
    test_standalone_latex_preview = r('standalone_latex', 'standalone_preview', add_preview=True)
    test_standalone_tex = r('standalone_tex', 'standalone')
    test_standalone_gitlab = r('standalone_gitlab', 'standalone_gitlab', use_gitlab_delimiters=True)
    test_standalone_gitlab_nested = r('standalone_gitlab_nested', 'standalone_gitlab_nested', use_gitlab_delimiters=True)
    test_standalone_gitlab_unclosed = r('standalone_gitlab_unclosed', 'standalone_gitlab_unclosed', use_gitlab_delimiters=True)
    test_begin_end = r('beginend', 'beginend')
    test_begin_end_preview = r('beginend', 'beginend_preview', add_preview=True)
    test_begin_end_inside_inline = r('beginend_inside_inline', 'beginend_inside_inline')
    test_begin_end_inside_standalone = r('beginend_inside_standalone', 'beginend_inside_standalone')
    test_begin_end_after_unclosed = r('beginend_after_unclosed', 'beginend_after_unclosed')
    test_begin_end_same_paragraph = r('beginend_same_paragraph', 'beginend_same_paragraph')
    test_begin_end_empty = r('beginend_empty', 'beginend_empty')
    test_begin_end_wrong_order = r('beginend_wrong_order', 'beginend_wrong_order')
    test_inline_asciimath = r('inline_asciimath', 'inline_asciimath', use_asciimath=True)
    test_line_break_latex = r('line_break_latex', 'line_break_latex')
    test_unclosed_latex = r('unclosed_latex', 'unclosed_latex')

    def test_standalone_gitlab_preview(self):
        md = Markdown(extensions=[makeExtension(
            use_gitlab_delimiters=True, add_preview=True)])
        self.assertEqual(
            '<div><span class="MathJax_Preview">```math\na &lt; b &amp; c\n```</span>'
            '<script type="math/tex; mode=display">\na < b & c\n</script></div>',
            md.convert('```math\na < b & c\n```')
        )

    def test_begin_end_after_reset(self):
        md = Markdown(extensions=['mdx_math'])
        md.convert('\\begin{equation*} unclosed')
        md.reset()
        self.verify('beginend', 'beginend', md=md)

    def test_make_extension(self):
        md = Markdown(extensions=[makeExtension(enable_dollar_delimiter=True)])
        self.verify('inline_tex', 'inline', md=md)


if __name__ == '__main__':
    unittest.main(verbosity=2)
