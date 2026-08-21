import io
import markdown
import html
from docx import Document as DocxReader

def parse_markdown_to_html(content: str) -> str:
    converted = markdown.markdown(
        content,
        extensions=['extra', 'tables', 'fenced_code', 'nl2br', 'sane_lists']
    )
    return converted

def parse_docx_to_html(file_bytes: bytes) -> str:
    try:
        doc = DocxReader(io.BytesIO(file_bytes))
        html_parts = []
        
        in_bullet_list = False
        in_numbered_list = False

        for p in doc.paragraphs:
            text = p.text.strip()
            if not text:
                continue

            style_name = p.style.name.lower() if p.style else ''
            
            run_html = ''
            for run in p.runs:
                chunk = html.escape(run.text)
                if run.bold:
                    chunk = f'<strong>{chunk}</strong>'
                if run.italic:
                    chunk = f'<em>{chunk}</em>'
                if run.underline:
                    chunk = f'<u>{chunk}</u>'
                run_html += chunk

            if not run_html:
                run_html = html.escape(text)

            if 'heading 1' in style_name:
                if in_bullet_list:
                    html_parts.append('</ul>')
                    in_bullet_list = False
                if in_numbered_list:
                    html_parts.append('</ol>')
                    in_numbered_list = False
                html_parts.append(f'<h1>{run_html}</h1>')
            elif 'heading 2' in style_name:
                if in_bullet_list:
                    html_parts.append('</ul>')
                    in_bullet_list = False
                if in_numbered_list:
                    html_parts.append('</ol>')
                    in_numbered_list = False
                html_parts.append(f'<h2>{run_html}</h2>')
            elif 'heading 3' in style_name:
                if in_bullet_list:
                    html_parts.append('</ul>')
                    in_bullet_list = False
                if in_numbered_list:
                    html_parts.append('</ol>')
                    in_numbered_list = False
                html_parts.append(f'<h3>{run_html}</h3>')
            elif 'list bullet' in style_name or text.startswith('• ') or text.startswith('- '):
                if in_numbered_list:
                    html_parts.append('</ol>')
                    in_numbered_list = False
                if not in_bullet_list:
                    html_parts.append('<ul>')
                    in_bullet_list = True
                cleaned = run_html.lstrip('• -')
                html_parts.append(f'<li>{cleaned}</li>')
            elif 'list number' in style_name:
                if in_bullet_list:
                    html_parts.append('</ul>')
                    in_bullet_list = False
                if not in_numbered_list:
                    html_parts.append('<ol>')
                    in_numbered_list = True
                html_parts.append(f'<li>{run_html}</li>')
            else:
                if in_bullet_list:
                    html_parts.append('</ul>')
                    in_bullet_list = False
                if in_numbered_list:
                    html_parts.append('</ol>')
                    in_numbered_list = False
                html_parts.append(f'<p>{run_html}</p>')

        if in_bullet_list:
            html_parts.append('</ul>')
        if in_numbered_list:
            html_parts.append('</ol>')

        for table in doc.tables:
            html_parts.append('<table border="1" style="border-collapse: collapse; width: 100%; margin: 12px 0;">')
            for row_idx, row in enumerate(table.rows):
                html_parts.append('<tr>')
                for cell in row.cells:
                    tag = 'th' if row_idx == 0 else 'td'
                    cell_text = html.escape(cell.text.strip())
                    html_parts.append(f'<{tag} style="padding: 8px; border: 1px solid #cbd5e1;">{cell_text}</{tag}>')
                html_parts.append('</tr>')
            html_parts.append('</table>')

        result = ''.join(html_parts)
        return result if result else '<p>Empty Word Document</p>'
    except Exception as e:
        return f'<p>Error parsing DOCX file: {html.escape(str(e))}</p>'

def parse_text_to_html(content: str) -> str:
    paragraphs = content.split('\n\n')
    html_parts = []
    for p in paragraphs:
        lines = p.split('\n')
        escaped_lines = [html.escape(line) for line in lines if line.strip()]
        if escaped_lines:
            html_parts.append(f'<p>{"<br>".join(escaped_lines)}</p>')
    return ''.join(html_parts) if html_parts else '<p></p>'