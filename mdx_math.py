'''
Math extension for Python-Markdown
==================================

Adds support for displaying math formulas using
[MathJax](http://www.mathjax.org/).

Author: 2015-2026, Dmitry Shachnev <mitya57@gmail.com>.
'''

import re
from html import escape
from xml.etree.ElementTree import Element

from markdown.extensions import Extension
from markdown.inlinepatterns import InlineProcessor
from markdown.preprocessors import Preprocessor
from markdown.util import AtomicString


def _wrap_node(node, preview_text, wrapper_tag):
    preview = Element('span', {'class': 'MathJax_Preview'})
    preview.text = AtomicString(preview_text)
    wrapper = Element(wrapper_tag)
    wrapper.extend([preview, node])
    return wrapper


class InlineMathPattern(InlineProcessor):
    def handleMatch(self, m, data):
        node = Element('script')
        node.set('type', self._content_type)
        node.text = AtomicString(m.group(2))
        if self._add_preview:
            node = _wrap_node(node, m.group(0), 'span')
        return node, m.start(0), m.end(0)


class DisplayMathPattern(InlineProcessor):
    def handleMatch(self, m, data):
        node = Element('script')
        node.set('type', f'{self._content_type}; mode=display')
        if '\\begin' in m.group(1):
            node.text = AtomicString(m.group(0))
        else:
            node.text = AtomicString(m.group(2))
        if self._add_preview:
            node = _wrap_node(node, m.group(0), 'div')
        return node, m.start(0), m.end(0)


class EnvironmentMathPattern(DisplayMathPattern):
    """
    Matches \\begin{name}, then the rest only if \\end{name} occurs later.
    """

    _full_re = re.compile(r'(?<!\\)(\\begin{([a-z]+?\*?)})(.+?)(\\end{\2})',
                          re.DOTALL)
    _end_re = re.compile(r'\\end{([a-z]+\*?)}')

    def __init__(self, md=None):
        super().__init__(r'(?<!\\)\\begin{([a-z]+\*?)}', md)
        # Distance of the last \end{name} from the end of the text, which
        # stays the same when an earlier match is replaced, for each name.
        # It covers the last _ends_length characters of _ends_data.
        self._last_ends = {}
        self._ends_data = ''
        self._ends_length = -1

    def handleMatch(self, m, data):
        length = len(data) - m.start(0)
        if data is not self._ends_data or length > self._ends_length:
            # Still valid if only the text before this \begin has changed.
            if (length > self._ends_length or
                    not self._ends_data.endswith(data[m.start(0):])):
                self._last_ends = {e.group(1): len(data) - e.start()
                                   for e in self._end_re.finditer(data)}
            self._ends_data = data
            self._ends_length = length
        # The body must not be empty.
        last_end = self._last_ends.get(m.group(1))
        if last_end is None or last_end >= len(data) - m.end(0):
            return None, None, None
        return super().handleMatch(self._full_re.match(data, m.start(0)), data)


class GitLabPreprocessor(Preprocessor):
    """
    Preprocessor for GitLab-style standalone syntax:

    ```math
    math goes here
    ```
    """

    def run(self, lines):
        new_lines = []
        # The lines of the current math block, starting with its opening
        # line, or None outside of a math block.
        math_lines = None

        for line in lines:
            if math_lines is None:
                if line.strip() == '```math':
                    math_lines = [line]
                else:
                    new_lines.append(line)
            elif line.strip() == '```':
                math_content = '\n'.join(math_lines[1:])
                html = '<script type="%s; mode=display">\n%s\n</script>\n'
                html %= (self._content_type, math_content)
                if self._add_preview:
                    preview = escape('\n'.join([*math_lines, line]), quote=False)
                    html = (f'<div><span class="MathJax_Preview">{preview}</span>'
                            f'{html.rstrip()}</div>\n')
                new_lines.append(self.md.htmlStash.store(html))
                math_lines = None
            else:
                math_lines.append(line)

        # A math block which is not closed stays as it is.
        if math_lines is not None:
            new_lines.extend(math_lines)
        return new_lines


class MathExtension(Extension):
    def __init__(self, *args, **kwargs):
        self.config = {
            'enable_dollar_delimiter':
                [False, 'Enable single-dollar delimiter'],
            'add_preview': [False, 'Add a preview node before each math node'],
            'use_asciimath':
                [False, 'Use AsciiMath syntax instead of TeX syntax'],
            'use_gitlab_delimiters':
                [False, 'Use GitLab-style $`...`$ delimiters'],
        }
        super().__init__(*args, **kwargs)

    def extendMarkdown(self, md):
        add_preview = self.getConfig('add_preview')
        use_asciimath = self.getConfig('use_asciimath')
        use_gitlab_delimiters = self.getConfig('use_gitlab_delimiters')
        content_type = 'math/asciimath' if use_asciimath else 'math/tex'

        # The body of \(...\) or \[...\] cannot contain its opener.
        inlinemathpatterns = (
            InlineMathPattern(r'(?<!\\|\$)(\$)([^\$]+)(\$)'),    #  $...$
            InlineMathPattern(                                   # \(...\)
                r'(?<!\\)(\\\()((?:[^\\]|\\[^(])+?)(\\\))'),
        )
        mathpatterns = (
            DisplayMathPattern(r'(?<!\\)(\$\$)([^\$]+)(\$\$)'),  # $$...$$
            DisplayMathPattern(                                  # \[...\]
                r'(?<!\\)(\\\[)((?:[^\\]|\\[^[])+?)(\\\])'),
            EnvironmentMathPattern(),                      # \begin...\end
        )
        if not self.getConfig('enable_dollar_delimiter'):
            inlinemathpatterns = inlinemathpatterns[1:]
        if use_asciimath:
            mathpatterns = mathpatterns[:-1]  # \begin...\end is TeX only
        if use_gitlab_delimiters:
            # https://gitlab.com/gitlab-org/gitlab/blob/master/doc/user/markdown.md#math
            inlinemathpatterns = (
                InlineMathPattern(r'(?<!\\)(\$`)([^`]+)(`\$)'),  # $`...`$
            )
            mathpatterns = ()
            preprocessor = GitLabPreprocessor(md)
            preprocessor._content_type = content_type
            preprocessor._add_preview = add_preview
            # we should have higher priority than 'fenced_code_block' which
            # has 25
            md.preprocessors.register(preprocessor, 'math-gitlab', 27)

        for i, pattern in enumerate(mathpatterns):
            pattern._add_preview = add_preview
            pattern._content_type = content_type
            # we should have higher priority than 'escape' which has 180
            # also begin/end pattern should have lower priority than all others
            priority = 184 if i == 2 else 185
            md.inlinePatterns.register(pattern, f'math-{i}', priority)
        for i, pattern in enumerate(inlinemathpatterns):
            pattern._add_preview = add_preview
            pattern._content_type = content_type
            # to use gitlab delimiters, we should have higher priority than
            # 'backtick' which has 190
            priority = 195 if use_gitlab_delimiters else 185
            md.inlinePatterns.register(pattern, f'math-inline-{i}', priority)
        if self.getConfig('enable_dollar_delimiter'):
            md.ESCAPED_CHARS.append('$')


def makeExtension(*args, **kwargs):
    return MathExtension(*args, **kwargs)
