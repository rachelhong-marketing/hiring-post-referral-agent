"""Write a simple Word (.docx) file with the standard library only. Supports headings, paragraphs, clickable links and shaded message boxes."""
import zipfile
from xml.sax.saxutils import escape

CT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>"""
RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>"""
STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="0F2245"/><w:sz w:val="36"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="360" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:color w:val="0F2245"/><w:sz w:val="28"/></w:rPr></w:style></w:styles>"""


class Doc:
    def __init__(self):
        self.body, self.links = [], []

    def _run(self, text, bold=False, italic=False, color=None, link=False):
        rpr = ""
        if bold:
            rpr += "<w:b/>"
        if italic:
            rpr += "<w:i/>"
        if link:
            rpr += '<w:color w:val="0563C1"/><w:u w:val="single"/>'
        elif color:
            rpr += f'<w:color w:val="{color}"/>'
        parts = escape(text).split("\n")
        inner = "<w:br/>".join(f'<w:t xml:space="preserve">{p}</w:t>' for p in parts)
        return f"<w:r>{'<w:rPr>' + rpr + '</w:rPr>' if rpr else ''}{inner}</w:r>"

    def _inline(self, parts, **fmt):
        out = ""
        for p in parts if isinstance(parts, list) else [parts]:
            if isinstance(p, tuple):
                self.links.append(p[1])
                out += f'<w:hyperlink r:id="rId{len(self.links) + 10}" w:history="1">{self._run(p[0], link=True)}</w:hyperlink>'
            else:
                out += self._run(p, **fmt)
        return out

    def heading(self, text, level=1):
        self.body.append(f'<w:p><w:pPr><w:pStyle w:val="Heading{level}"/></w:pPr>{self._run(text)}</w:p>')

    def para(self, parts, bold=False, italic=False, color=None):
        self.body.append(f"<w:p>{self._inline(parts, bold=bold, italic=italic, color=color)}</w:p>")

    def message(self, label, text):
        """A bold label, then the message in a shaded box so it is easy to copy."""
        self.para(label, bold=True)
        self.body.append('<w:p><w:pPr><w:pBdr><w:top w:val="single" w:sz="4" w:space="4" w:color="B8944A"/><w:left w:val="single" w:sz="4" w:space="4" w:color="B8944A"/>'
                         '<w:bottom w:val="single" w:sz="4" w:space="4" w:color="B8944A"/><w:right w:val="single" w:sz="4" w:space="4" w:color="B8944A"/></w:pBdr>'
                         '<w:shd w:val="clear" w:color="auto" w:fill="F8F6F2"/><w:ind w:left="144" w:right="144"/></w:pPr>' + self._run(text) + "</w:p>")

    def save(self, path):
        rels = "".join(f'<Relationship Id="rId{i + 11}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="{escape(u, {chr(34): "&quot;"})}" TargetMode="External"/>'
                       for i, u in enumerate(self.links))
        doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'
               + "".join(self.body) + '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1200" w:right="1300" w:bottom="1200" w:left="1300" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>')
        docrels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' + rels + "</Relationships>")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", CT)
            z.writestr("_rels/.rels", RELS)
            z.writestr("word/document.xml", doc)
            z.writestr("word/styles.xml", STYLES)
            z.writestr("word/_rels/document.xml.rels", docrels)
