"""Build the IEEE Access Word manuscript from the official template.

  python scripts/make_paper_assets.py          # numbers from results/
  python scripts/make_ieee_docx.py --template Access-Template-2024.docx --out paper/ObjectGraph-Agent_IEEE-Access.docx

Keeps the template's styles, title block, headers/footers and two-column
layout, and replaces its instructional content with the paper. Every result
number comes from paper/generated/numbers.tex and results/*.json. Citations are
numbered in order of first appearance, as IEEE requires.

Inline mark-up in the text below:
  {i:..} italic  {b:..} bold  {sub:..} {sup:..}  {cite:key1,key2}
  {N:Macro} number from numbers.tex  {P:..} red [PENDING] slot  {T:..} blue [TO ADD] slot
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]

# --------------------------------------------------------------------------- references
sys.path.insert(0, str(Path(__file__).resolve().parent))
from plain_style import plain  # noqa: E402

# Release that produces every number in the article, and its Zenodo DOI.
# Set ZENODO_DOI to the DOI Zenodo gives the GitHub release PAPER_TAG.
PAPER_TAG = "paper-v1.37"
ZENODO_DOI = "10.5281/zenodo.TO-BE-ADDED"

REFS = {
 "hong2024metagpt": 'S. Hong {i:et al.}, “MetaGPT: Meta programming for a multi-agent collaborative framework,” in {i:Proc. Int. Conf. Learn. Represent. (ICLR)}, 2024.',
 "qian2024chatdev": 'C. Qian {i:et al.}, “ChatDev: Communicative agents for software development,” in {i:Proc. 62nd Annu. Meeting Assoc. Comput. Linguistics (ACL)}, 2024, pp. 15174–15186, doi: 10.18653/v1/2024.acl-long.810.',
 "wu2023autogen": 'Q. Wu {i:et al.}, “AutoGen: Enabling next-gen LLM applications via multi-agent conversations,” in {i:Proc. 1st Conf. Lang. Model. (COLM)}, 2024, pp. 6490–6535, doi: 10.52202/087200-0266.',
 "ke2025maszero": 'Z. Ke {i:et al.}, “MAS-Zero: Designing multi-agent systems with zero supervision,” presented at the {i:NeurIPS Workshop Scaling Environments for Agents}, 2025, {i:arXiv:2505.14996}.',
 "hu2025adas": 'S. Hu, C. Lu, and J. Clune, “Automated design of agentic systems,” in {i:Proc. Int. Conf. Learn. Represent. (ICLR)}, 2025.',
 "zhang2025aflow": 'J. Zhang {i:et al.}, “AFlow: Automating agentic workflow generation,” in {i:Proc. Int. Conf. Learn. Represent. (ICLR)}, 2025.',
 "zhang2025maas": 'G. Zhang, L. Niu, J. Fang, K. Wang, L. Bai, and X. Wang, “Multi-agent architecture search via agentic supernet,” in {i:Proc. 42nd Int. Conf. Mach. Learn. (ICML)}, vol. 267, 2025, pp. 75834–75852.',
 "kim2025scaling": 'Y. Kim {i:et al.}, “Towards a science of scaling agent systems,” 2025, {i:arXiv:2512.08296}.',
 "li2026scalingbehavior": 'J. Li, Z. Gu, Y. Cai, and H. Feng, “Scaling behavior of single LLM-driven multi-agent systems,” 2026, {i:arXiv:2606.00655}.',
 "bertalanic2026ringelmann": 'B. Bertalanič and C. Fortuna, “The Ringelmann effect in multi-agent LLM systems: A scaling law for effective team size,” in {i:Proc. Adv. Neural Inf. Process. Syst. (NeurIPS)}, 2026, {i:arXiv:2606.02646}.',
 "zhang2026rethinking": 'J. Zhang {i:et al.}, “Rethinking the evaluation of efficiency methods for multi-agent systems,” in {i:Proc. Conf. Empirical Methods Natural Lang. Process. (EMNLP)}, 2026, doi: 10.18653/v1/2026.emnlp-main.798.',
 "jwalapuram2026illusion": 'P. Jwalapuram {i:et al.}, “The illusion of multi-agent advantage,” in {i:Proc. Adv. Neural Inf. Process. Syst. (NeurIPS)}, 2026, {i:arXiv:2606.13003}.',
 "cemri2025why": 'M. Cemri {i:et al.}, “Why do multi-agent LLM systems fail?” in {i:Proc. Adv. Neural Inf. Process. Syst. (NeurIPS) Datasets Benchmarks Track}, vol. 38, 2025, pp. 135676–135729, doi: 10.52202/085713-4082.',
 "parnas1972criteria": 'D. L. Parnas, “On the criteria to be used in decomposing systems into modules,” {i:Commun. ACM}, vol. 15, no. 12, pp. 1053–1058, Dec. 1972, doi: 10.1145/361598.361623.',
 "chidamber1994metrics": 'S. R. Chidamber and C. F. Kemerer, “A metrics suite for object oriented design,” {i:IEEE Trans. Softw. Eng.}, vol. 20, no. 6, pp. 476–493, Jun. 1994, doi: 10.1109/32.295895.',
 "conway1968committees": 'M. E. Conway, “How do committees invent?” {i:Datamation}, vol. 14, no. 4, pp. 28–31, Apr. 1968.',
 "cheng2026oopmas": 'Q. Cheng {i:et al.}, “OOPMAS: Object-oriented multi-agent systems for query-level workflow generation,” 2026, {i:arXiv:2610.07787}.',
 "wei2026modeldriven": 'R. Wei {i:et al.}, “Model-driven discipline for multi-agent LLMs: Requirement-to-verification generation of traceable system models,” 2026, {i:arXiv:2607.16708}.',
 "zhang2025gdesigner": 'G. Zhang {i:et al.}, “G-Designer: Architecting multi-agent communication topologies via graph neural networks,” in {i:Proc. 42nd Int. Conf. Mach. Learn. (ICML)}, vol. 267, 2025, pp. 76678–76692.',
 "zhang2025agentprune": 'G. Zhang {i:et al.}, “Cut the crap: An economical communication pipeline for LLM-based multi-agent systems,” in {i:Proc. Int. Conf. Learn. Represent. (ICLR)}, 2025.',
 "wang2025agentdropout": 'Z. Wang {i:et al.}, “AgentDropout: Dynamic agent elimination for token-efficient and high-performance LLM-based multi-agent collaboration,” in {i:Proc. 63rd Annu. Meeting Assoc. Comput. Linguistics (ACL)}, 2025, pp. 24013–24035, doi: 10.18653/v1/2025.acl-long.1170.',
 "li2026argdesigner": 'S. Li, Y. Liu, Q. Wen, C. Zhang, and S. Pan, “Assemble your crew: Automatic multi-agent communication topology design via autoregressive graph generation,” in {i:Proc. AAAI Conf. Artif. Intell.}, vol. 40, no. 28, 2026, pp. 23142–23150, doi: 10.1609/aaai.v40i28.39481.',
 "hu2025evomac": 'Y. Hu {i:et al.}, “Self-evolving multi-agent collaboration networks for software development,” in {i:Proc. Int. Conf. Learn. Represent. (ICLR)}, 2025.',
 "yang2026cocoder": 'X. Yang, L. Nie, E. Chandra, S. Gannutin, F. Lin, and S. Chaudhuri, “When parallelism pays off: Cohesion-aware task partitioning for multi-agent coding,” in {i:Proc. Adv. Neural Inf. Process. Syst. (NeurIPS)}, 2026, {i:arXiv:2606.00953}.',
 "rosvall2008infomap": 'M. Rosvall and C. T. Bergstrom, “Maps of random walks on complex networks reveal community structure,” {i:Proc. Natl. Acad. Sci. USA}, vol. 105, no. 4, pp. 1118–1123, Jan. 2008, doi: 10.1073/pnas.0706851105.',
 "mancoridis1998bunch": 'S. Mancoridis, B. S. Mitchell, C. Rorres, Y.-F. Chen, and E. R. Gansner, “Using automatic clustering to produce high-level system organizations of source code,” in {i:Proc. 6th Int. Workshop Program Comprehension (IWPC)}, 1998, pp. 45–52, doi: 10.1109/WPC.1998.693283.',
 "mitchell2006bunch": 'B. S. Mitchell and S. Mancoridis, “On the automatic modularization of software systems using the Bunch tool,” {i:IEEE Trans. Softw. Eng.}, vol. 32, no. 3, pp. 193–208, Mar. 2006, doi: 10.1109/TSE.2006.31.',
 "wirfsbrock1989responsibility": 'R. Wirfs-Brock and B. Wilkerson, “Object-oriented design: A responsibility-driven approach,” in {i:Proc. Conf. Object-Oriented Program. Syst., Lang. Appl. (OOPSLA)}, 1989, pp. 71–75, doi: 10.1145/74877.74885.',
 "he2026desbench": 'X. He, R. Chen, and J. Cao, “From what to how: Bridging user requirements with software development using large language models,” 2026, {i:arXiv:2602.13611}.',
 "giannouris2025nomad": 'P. Giannouris and S. Ananiadou, “NOMAD: A multi-agent LLM system for UML class diagram generation from natural language requirements,” in {i:Proc. 14th Int. Conf. Model-Based Softw. Syst. Eng. (MODELSWARD)}, Marbella, Spain, 2026, pp. 257–264.',
 "li2024devbench": 'B. Li {i:et al.}, “Prompting large language models to tackle the full software development lifecycle: A case study,” in {i:Proc. 31st Int. Conf. Comput. Linguistics (COLING)}, Abu Dhabi, UAE, 2025, pp. 7511–7531 (benchmark released as DevBench/DevEval).',
 "kamola2019conway": 'M. Kamola, “How to verify Conway’s law for open source projects,” {i:IEEE Access}, vol. 7, pp. 38469–38480, 2019, doi: 10.1109/ACCESS.2019.2905671.',
 "borowski2024scg": 'K. Borowski, B. Baliś, and T. Orzechowski, “Semantic code graph—An information model to facilitate software comprehension,” {i:IEEE Access}, vol. 12, pp. 27279–27310, 2024, doi: 10.1109/ACCESS.2024.3351845.',
 "hubert1985ari": 'L. Hubert and P. Arabie, “Comparing partitions,” {i:J. Classif.}, vol. 2, no. 1, pp. 193–218, 1985, doi: 10.1007/BF01908075.',
 "blondel2008louvain": 'V. D. Blondel, J.-L. Guillaume, R. Lambiotte, and E. Lefebvre, “Fast unfolding of communities in large networks,” {i:J. Stat. Mech.}, vol. 2008, no. 10, Art. no. P10008, Oct. 2008, doi: 10.1088/1742-5468/2008/10/P10008.',
 "dilshan2026zenodo": 'Y. Dilshan, A. Aponso, L. Chandradeva, and M. Edirisooriya, “ObjectGraph-Agent: Code, pre-registrations and results,” Zenodo, software, version ' + PAPER_TAG + ', Jan. 2027, doi: ' + ZENODO_DOI + '.',
 "li2026realbench": 'J. Li {i:et al.}, “RealBench: A repo-level code generation benchmark aligned with real-world software development practices,” {i:Proc. ACM Softw. Eng.}, vol. 3, no. FSE, pp. 1735–1756, 2026, doi: 10.1145/3797106.',
 "wooldridge2000gaia": 'M. Wooldridge, N. R. Jennings, and D. Kinny, “The Gaia methodology for agent-oriented analysis and design,” {i:Auton. Agent. Multi Agent Syst.}, vol. 3, no. 3, pp. 285–312, 2000, doi: 10.1023/A:1010071910869.',
 "bresciani2004tropos": 'P. Bresciani, A. Perini, P. Giorgini, F. Giunchiglia, and J. Mylopoulos, “Tropos: An agent-oriented software development methodology,” {i:Auton. Agent. Multi Agent Syst.}, vol. 8, no. 3, pp. 203–236, 2004, doi: 10.1023/B:AGNT.0000018806.20944.ef.',
 "padgham2002prometheus": 'L. Padgham and M. Winikoff, “Prometheus: A methodology for developing intelligent agents,” in {i:Agent-Oriented Software Engineering III} (LNCS 2585). Berlin, Germany: Springer, 2003, pp. 174–185, doi: 10.1007/3-540-36540-0_14.',
 "beck1989crc": 'K. Beck and W. Cunningham, “A laboratory for teaching object-oriented thinking,” in {i:Proc. Conf. Object-Oriented Program. Syst., Lang. Appl. (OOPSLA)}, 1989, pp. 1–6, doi: 10.1145/74877.74879.',
 "wang2026codeteam": 'Y. Wang, R. Li, P. Liang, Q. Feng, Z. Li, M. Shahin, and A. A. Khan, “CodeTeam: An LLM-powered multi-agent framework for repository-level code generation,” 2026, {i:arXiv:2606.22082}.',
 "anthropic2026claude": 'Anthropic, “Claude (Claude Opus 5.5),” large language model, 2026. [Online]. Available: https://www.anthropic.com/claude',
 "holm1979simple": 'S. Holm, “A simple sequentially rejective multiple test procedure,” {i:Scand. J. Stat. Theory Appl.}, vol. 6, no. 2, pp. 65–70, 1979.',
}

# --------------------------------------------------------------------------- inline markup -> runs
ORDER: list[str] = []
NUMS: dict[str, str] = {}


def cite(keys: str) -> str:
    nums = []
    for k in [x.strip() for x in keys.split(",")]:
        if k not in REFS:
            raise KeyError(f"unknown citation {k}")
        if k not in ORDER:
            ORDER.append(k)
        nums.append(ORDER.index(k) + 1)
    nums = sorted(set(nums))
    parts, i = [], 0
    while i < len(nums):          # IEEE: [1], [2] or [3]–[5]
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        parts.append(f"[{nums[i]}]–[{nums[j]}]" if j - i >= 2 else ", ".join(f"[{n}]" for n in nums[i:j + 1]))
        i = j + 1
    return ", ".join(parts)


TOKEN = re.compile(r"\{(i|b|sub|sup|cite|N|P|T|bi):([^{}]*)\}")


def runs(text: str, base: str = "") -> str:
    """Convert mark-up to <w:r> elements. base = extra rPr (e.g. small font)."""
    out, pos = [], 0

    def r(t: str, rpr: str = "") -> str:
        if not t:
            return ""
        t = escape(t)
        props = rpr + base
        return f'<w:r>{"<w:rPr>" + props + "</w:rPr>" if props else ""}<w:t xml:space="preserve">{t}</w:t></w:r>'

    for m in TOKEN.finditer(text):
        out.append(r(text[pos:m.start()]))
        tag, val = m.group(1), m.group(2)
        if tag == "i":
            out.append(r(val, "<w:i/>"))
        elif tag == "b":
            out.append(r(val, "<w:b/>"))
        elif tag == "bi":
            out.append(r(val, "<w:b/><w:i/>"))
        elif tag == "sub":
            out.append(r(val, '<w:vertAlign w:val="subscript"/>'))
        elif tag == "sup":
            out.append(r(val, '<w:vertAlign w:val="superscript"/>'))
        elif tag == "cite":
            out.append(r(cite(val)))
        elif tag == "N":
            out.append(r(NUMS[val]))
        elif tag == "P":
            out.append(r(f"[PENDING: {val}]", '<w:color w:val="C00000"/>'))
        elif tag == "T":
            out.append(r(f"[TO ADD: {val}]", '<w:color w:val="1F4E9A"/>'))
        pos = m.end()
    out.append(r(text[pos:]))
    return "".join(out)


def para(style: str, text: str, extra_ppr: str = "", base: str = "") -> str:
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{extra_ppr}</w:pPr>{runs(text, base)}</w:p>'


# --------------------------------------------------------------------------- document pieces
SECT_2COL_CONT = ('<w:sectPr>{refs}<w:type w:val="continuous"/><w:pgSz w:w="11520" w:h="15660" w:code="1"/>'
                  '<w:pgMar w:top="1280" w:right="740" w:bottom="1040" w:left="740" w:header="360" w:footer="640" w:gutter="0"/>'
                  '<w:cols w:num="2" w:space="400"/><w:docGrid w:linePitch="360"/></w:sectPr>')
SECT_1COL_CONT = SECT_2COL_CONT.replace('<w:cols w:num="2" w:space="400"/>', '<w:cols w:space="720"/>')


class Doc:
    def __init__(self):
        self.body: list[str] = []
        self.h2num: int | None = None
        self.next_num = 200
        self.new_nums: list[str] = []
        self.images: list[tuple[str, Path]] = []
        self.fig = 0
        self.tab = 0
        self.tkeys: dict[str, str] = {}
        self.fkeys: dict[str, int] = {}

    def h1(self, title: str, first: bool = False, numbered: bool = True):
        style = ("H1ListNoSpace" if first else "H1ListSpace") if numbered else "H1"
        self.body.append(para(style, title.upper(), "<w:keepNext/><w:keepLines/>"))   # never strand a heading at a column foot
        self.h2num = None

    def h2(self, title: str):
        if self.h2num is None:
            self.h2num = self.next_num
            self.next_num += 1
            self.new_nums.append(f'<w:num w:numId="{self.h2num}"><w:abstractNumId w:val="1"/>'
                                 f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>')
        self.body.append(f'<w:p><w:pPr><w:pStyle w:val="H2Cont"/><w:keepNext/><w:keepLines/><w:numPr><w:ilvl w:val="0"/>'
                         f'<w:numId w:val="{self.h2num}"/></w:numPr></w:pPr>{runs(title.upper())}</w:p>')

    def p(self, text: str, first: bool = False, keep: bool = False):
        # keep: hold the paragraph's lines together (with a heading's keep-with-next, moves the heading off a column foot)
        extra = "<w:keepLines/>" if keep else ""
        self.body.append(para("PARA" if first else "PARAIndent", plain(text), extra + "<w:widowControl/>"))

    def eq(self, text: str, number: int):
        # column width = (11520 - 2*740 - 400) / 2 = 4820 twips: centre tab mid-column, right tab at the edge
        self.body.append(f'<w:p><w:pPr><w:pStyle w:val="Equation"/><w:tabs><w:tab w:val="clear" w:pos="4584"/>'
                         f'<w:tab w:val="clear" w:pos="4840"/><w:tab w:val="center" w:pos="2410"/><w:tab w:val="right" w:pos="4800"/></w:tabs>'
                         f'<w:ind w:left="0" w:right="0" w:firstLine="0"/><w:jc w:val="left"/></w:pPr>'
                         f'<w:r><w:tab/></w:r>{runs(text)}'
                         f'<w:r><w:rPr><w:i w:val="0"/></w:rPr><w:tab/><w:t>({number})</w:t></w:r></w:p>')

    def figure(self, png: Path, caption: str, width_in: float = 3.45, key: str | None = None):
        from PIL import Image
        self.fig += 1
        if key:
            self.fkeys[key] = self.fig
        rid = f"rIdFig{self.fig}"
        self.images.append((rid, png))
        w, h = Image.open(png).size
        cx = int(width_in * 914400)
        cy = int(cx * h / w)
        drawing = (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
                   f'<wp:docPr id="{900 + self.fig}" name="Figure {self.fig}"/><wp:cNvGraphicFramePr/>'
                   '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                   '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                   '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                   f'<pic:nvPicPr><pic:cNvPr id="{900 + self.fig}" name="fig{self.fig}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
                   f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                   f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
                   '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
                   '</wp:inline></w:drawing></w:r>')
        self.body.append(f'<w:p><w:pPr><w:pStyle w:val="FigureCaption"/><w:keepNext/><w:jc w:val="center"/></w:pPr>{drawing}</w:p>')
        self.body.append(para("FigCaption", plain(caption), "<w:keepLines/>"))

    def photo(self, png: Path, n: int) -> str:
        """Author photo, 1 in x 1.25 in, floating at the left of the biography (square wrap)."""
        rid = f"rIdPhoto{n}"
        self.images.append((rid, png))
        cx, cy = 914400, int(914400 * 1.25)
        return (f'<w:r><w:drawing><wp:anchor distT="0" distB="45720" distL="0" distR="91440" simplePos="0" '
                f'relativeHeight="{251658240 + n}" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="0">'
                '<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="column"><wp:posOffset>0</wp:posOffset></wp:positionH>'
                '<wp:positionV relativeFrom="paragraph"><wp:posOffset>0</wp:posOffset></wp:positionV>'
                f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapSquare wrapText="bothSides"/>'
                f'<wp:docPr id="{800 + n}" name="Author photo {n}"/><wp:cNvGraphicFramePr/>'
                '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                f'<pic:nvPicPr><pic:cNvPr id="{800 + n}" name="photo{n}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
                '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
                '</wp:anchor></w:drawing></w:r>')

    def table(self, title: str, header: list[str], rows: list[list[str]], widths: list[int], size: int = 14,
              notes: str | None = None, key: str | None = None):
        """widths in twips; size in half-points."""
        self.tab += 1
        roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV"][self.tab - 1]
        if key:
            self.tkeys[key] = roman
        self.body.append(para("TableTitle", f"TABLE {roman}", "<w:keepNext/>"))
        self.body.append(para("TableTitle", title, "<w:keepNext/>"))
        base = f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'

        def cell(t: str, w: int, bold: bool = False, top: bool = False, bottom: bool = False, keep: bool = True) -> str:
            borders = ""
            if top or bottom:
                borders = "<w:tcBorders>" + ('<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>' if top else "") + \
                          ('<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>' if bottom else "") + "</w:tcBorders>"
            txt = f"{{b:{t}}}" if bold and t else t
            return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{borders}</w:tcPr>'
                    f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:before="0" w:after="0"/><w:jc w:val="left"/></w:pPr>{runs(txt, base)}</w:p></w:tc>')

        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        trs = ["<w:tr><w:trPr><w:tblHeader/></w:trPr>" + "".join(cell(h, w, True, True, True) for h, w in zip(header, widths)) + "</w:tr>"]
        for k, row in enumerate(rows):
            last = k == len(rows) - 1
            trs.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>" + "".join(cell(c, w, bottom=last, keep=not last) for c, w in zip(row, widths)) + "</w:tr>")
        self.body.append(f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:jc w:val="center"/>'
                         f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="50" w:type="dxa"/><w:right w:w="50" w:type="dxa"/></w:tblCellMar>'
                         f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
        if notes:
            self.body.append(para("FootnoteText", plain(notes), '<w:spacing w:before="40" w:after="160"/>'))
        else:
            self.body.append('<w:p><w:pPr><w:spacing w:before="0" w:after="120"/></w:pPr></w:p>')

    def section_break(self, cols: int, refs: str = ""):
        sp = SECT_2COL_CONT if cols == 2 else SECT_1COL_CONT
        self.body.append(f'<w:p><w:pPr><w:spacing w:before="0" w:after="0"/>{sp.format(refs=refs)}</w:pPr></w:p>')


# --------------------------------------------------------------------------- content
REV = json.loads((ROOT / "paper/generated/revision.json").read_text())


SUPP: list = []   # material moved to the supplementary file: ("t", key, title, header, rows, notes) or ("f", key, png, caption)


def supp_table(d: Doc, key: str, title: str, header: list, rows: list, notes: str = "") -> None:
    d.tkeys[key] = f"S{sum(1 for x in SUPP if x[0] == 't') + 1}"
    SUPP.append(("t", key, title, header, rows, notes))


def supp_figure(d: Doc, key: str, png: Path, caption: str) -> None:
    d.fkeys[key] = f"S{sum(1 for x in SUPP if x[0] == 'f') + 1}"
    SUPP.append(("f", key, png, caption))


def write_supplement(path: Path, resolve) -> None:
    """Supplementary material: side tables and figures moved out of the article (comment from the external reviewer)."""
    import docx
    from docx.shared import Pt, Inches

    def plain(t: str) -> str:
        t = resolve(str(t))
        t = re.sub(r"\{(?:i|b|bi|sub|sup):([^{}]*)\}", r"\1", t)
        return re.sub(r"\{N:(\w+)\}", lambda m: NUMS.get(m.group(1), m.group(1)), t)
    doc = docx.Document()
    st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(10)
    doc.add_heading("Supplementary Material", level=1)
    doc.add_paragraph("ObjectGraph-Agent: Is One Coding Agent Enough? Pre-Registered Tests of Team Sizing From UML Class "
                      "Diagrams. Y. Dilshan, A. Aponso, L. Chandradeva and M. Edirisooriya. These tables and figures support Sections V "
                      "to VII of the article; every value is generated from the repository's results files.")
    for item in SUPP:
        if item[0] == "t":
            _, key, title, header, rows, notes = item
            n = [x[1] for x in SUPP if x[0] == "t"].index(key) + 1
            c = doc.add_paragraph(); r = c.add_run(f"TABLE S{n}. {plain(title)}"); r.bold = True
            c.paragraph_format.keep_with_next = True
            tb = doc.add_table(rows=1, cols=len(header)); tb.style = "Table Grid"
            from docx.oxml import OxmlElement
            from docx.oxml.ns import qn
            trPr = tb.rows[0]._tr.get_or_add_trPr(); h_el = OxmlElement("w:tblHeader"); h_el.set(qn("w:val"), "true"); trPr.append(h_el)
            for k, h in enumerate(header):
                tb.rows[0].cells[k].text = plain(h)
                for run in tb.rows[0].cells[k].paragraphs[0].runs:
                    run.bold = True
            for row in rows:
                cells = tb.add_row().cells
                for k, v in enumerate(row):
                    cells[k].text = plain(v)
            for i_row, row in enumerate(tb.rows):
                tp = row._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); tp.append(cs)
                for cell in row.cells:
                    for para in cell.paragraphs:
                        if i_row < 2:
                            para.paragraph_format.keep_with_next = True
                        for run in para.runs:
                            run.font.size = Pt(8)
            if notes:
                q = doc.add_paragraph(plain(notes)); q.runs[0].font.size = Pt(8)
        else:
            _, key, png, caption = item
            n = [x[1] for x in SUPP if x[0] == "f"].index(key) + 1
            doc.add_picture(str(png), width=Inches(6.0))
            doc.paragraphs[-1].paragraph_format.keep_with_next = True
            c = doc.add_paragraph(); r = c.add_run(f"FIGURE S{n}. "); r.bold = True; c.add_run(plain(caption))
    doc.save(path)


def build_content(d: Doc, S: dict, REFT: list) -> dict:
    AG = json.loads((ROOT / "paper/generated/agent.json").read_text())
    AG = {k: (v.replace("Fig. 4", "Fig. @@F:pilotfig@@").replace("Fig. 5", "Fig. @@F:teamsfig@@") if isinstance(v, str) else v)
          for k, v in AG.items()}
    E2 = json.loads((ROOT / "paper/generated/exp2.json").read_text())
    E2["protocol"] = E2["protocol"].replace("Seventeen projects qualify; ", "Seventeen projects qualify, and ").replace(" are unusable because", " of them are unusable because")
    E2["structural"] = E2["structural"].replace("and the recommended size grows with difficulty: on average", "and the recommended size varies with difficulty and is largest at level 4. On average")
    X = json.loads((ROOT / "paper/generated/extensions.json").read_text())
    has7 = bool(X.get("exp7"))
    n_exp = "eight" if has7 else "seven"
    N5 = X["exp5_numbers"]
    has_pilot = bool(AG.get("pilot_rows"))
    ref_tab = "Table @@T:devref@@"
    multi = [p for p in S["projects"] if p["duty"]["k_star"] > 1]
    single = sorted([p for p in S["projects"] if p["duty"]["k_star"] == 1], key=lambda p: p["project"].lower())
    single_list = ", ".join(f'{p["project"]} ({p["duty"]["n"]})' for p in single)

    d.h1("Introduction", first=True)
    d.p("Coding agents built on large language models (LLMs) now write whole programs, and many systems split a program among several agents that each play a role, such as architect, programmer, or tester {cite:hong2024metagpt,qian2024chatdev,wu2023autogen}. Before such a team starts, someone must decide how many agents to use and which part of the program each one writes. Today this is done with fixed role templates {cite:hong2024metagpt,qian2024chatdev}, by asking a model to propose a team {cite:ke2025maszero}, or by searching for a team with scored runs {cite:hu2025adas,zhang2025aflow,zhang2025maas}. None of these gives a rule that can be stated, tested, and repeated before the work starts.", first=True)
    d.p("Splitting is not free. Jwalapuram {i:et al.} found that automatically generated multi-agent systems often perform worse than a single agent at several times the cost {cite:jwalapuram2026illusion}, Zhang {i:et al.} found that many reported efficiency gains appear where a single agent or a randomly pruned system already does well {cite:zhang2026rethinking}, and Cemri {i:et al.} identified unclear role specification as a major cause of multi-agent failure {cite:cemri2025why}. Kim {i:et al.} report that coordination can hurt on tasks whose steps depend on each other {cite:kim2025scaling}, Li {i:et al.} that the best number of agents depends on the task and the model {cite:li2026scalingbehavior}, and Bertalanič and Fortuna that the effective size of a team grows more slowly than its head count {cite:bertalanic2026ringelmann}. Whether to split, and how, therefore needs its own method and its own controls.")
    d.p("Software engineering offers a natural place to look for such a rule. In design-first development, a class diagram is written before the code: it lists the classes a program will have, the methods each class provides, and how the classes depend on each other, and LLM pipelines can now produce such diagrams from requirements {cite:giannouris2025nomad,yang2026cocoder}. A good decomposition keeps related responsibilities together and dependencies between parts few {cite:parnas1972criteria,chidamber1994metrics}, and Conway observed that the structure of a system mirrors the communication structure of the team that builds it {cite:conway1968committees}. If each agent receives a part that is cohesive and loosely coupled, the agents should need to coordinate less. A Unified Modeling Language (UML) class diagram is therefore a candidate input for deciding, before any code exists, whether to split the work and how.")
    d.p("This article tests that idea. ObjectGraph-Agent turns a class diagram into a graph of {i:duties}, one per method, cuts the graph at the size that maximizes modularization quality, and returns the number of agents, possibly one, with the duties each agent owns. No model is called. The article asks four questions, each with a short label: does the duty graph give cohesive, loosely coupled teams (RQ1, structure), can the design tell when one agent is enough (RQ2, when to split), are the teams it recommends better or cheaper than one agent, random teams, and a published system (RQ3, team value), and why do large teams fail, and does a shared interface prevent it (RQ4, failure mechanism)? It answers them with a structural study of 83 public designs and " + n_exp + " pre-registered experiments with four LLMs on two public benchmarks, including a published multi-agent system as a baseline. Table @@T:rq@@ maps each question to the sections that answer it and gives a verdict.")
    d.table("Research Questions, Where They Are Answered, the Answers, and the Verdicts",
            ["Question", "Sections", "Answer", "Verdict"], X["rq_rows"], [1150, 720, 2030, 900], size=14, key="rq")
    d.p("{bi:Main contribution:} pre-registered evidence, with positive, mixed, and negative results kept apart. Positive: the design graph gives structurally sound teams, with 52–97% less cross-agent dependency than random teams of the same sizes and no class ever split, and where it said one agent, one agent passed more tests than the best two-agent split (14 fresh projects, Holm p = 0.024), a result that survives every robustness check" + (", although not significant with a second model" if has7 else "") + ". " + f"One agent given the whole design also passed {100 * N5['g2']:.0f}% of the tests against {100 * N5['mg']:.0f}% for a published multi-agent system, MetaGPT, which used {N5['ratio']:.0f} times the tokens and won on none of {N5['n']} projects. " + "Negative: no team recommended by the rule reliably beat one agent with any of four models, the teams used a median 2.5 times as many tokens over the 21 team projects run with gpt-6-luna, and the rule predicted where splitting pays no better than simple size rules. Taken together, the findings support the duty graph as a structural tool and a signal for when not to split, and one design-informed agent as a strong default, while limiting claims that design-based teams improve correctness, for the Python projects, models, and single-pass orchestrator studied here. The novelty lies in the test, not in a new agent system, since every rule and analysis was fixed before any run. In detail, the article contributes the following:")
    for t in [
        "1) A formulation of team sizing before execution as cutting a design-derived duty graph, in which one agent is a legitimate answer, and a deterministic rule that computes it with modularization quality (MQ) and a closed-form random baseline (Sections III and IV).",
        "2) A structural study on all {N:NProjects} DevBench and 61 RealBench designs that compares the rule with simpler policies and community detection (Section V).",
        "3) " + n_exp.capitalize() + " pre-registered agent experiments with four models (Sections VI to X), including a confirmatory study on 20 fresh projects that separates the decision to split from the choice of size, a failure analysis of large teams, a registered test of interface contracts, " + ("a published multi-agent baseline (MetaGPT), and a replication with a second model" if has7 else "and a published multi-agent baseline (MetaGPT)") + ". A synthesis gives practical guidance (Section XI).",
        "4) Released code, pre-registration history, and per-run result files, from which every table can be rebuilt without calling a model, with the model responses of the DevBench runs (Section XIII).",
    ]:
        d.p(t)
    d.p("{i:Use of artificial intelligence (AI) in preparing this article:} first drafts of the text of Sections I to XIV and of the code were written with the help of Claude {cite:anthropic2026claude} and revised and checked by the authors. The section Use of Generative AI Tools states what was done in each part of the article.")

    d.h1("Related Work")
    d.p("Work on sizing agent teams falls into five groups: teams fixed by hand or proposed by a model, teams found by search or learning, studies of how many agents a task needs, design-first partitioning of code, and software modularization. The first three size teams from roles or from scored executions, while this article sizes them from a design before execution. The closest work, Co-Coder, also partitions a design, and Table @@T:cmp@@ compares the approaches.", first=True)
    d.h2("Hand-designed and model-designed teams")
    d.p("MetaGPT and ChatDev encode software-company roles by hand {cite:hong2024metagpt,qian2024chatdev}, and AutoGen provides conversation primitives without a sizing rule {cite:wu2023autogen}. MAS-Zero has a meta-agent build a system per problem from its own feedback, with no validation set {cite:ke2025maszero}. OOPMAS treats agents as objects and generates query-level workflows {cite:cheng2026oopmas}, and RADIANT combines model-driven engineering with a fixed multi-agent pipeline to derive traceable system models from requirements {cite:wei2026modeldriven}. CodeTeam lets Architect agents propose project-specific plans that fix the number of Developer agents and assign each file an owner, and a chief technology officer (CTO) agent chooses among them, while a quality-assurance (QA) agent runs tests and drives repairs {cite:wang2026codeteam}. These systems decide roles by convention or by model judgment, and they do not derive the number of agents from a measurable property of the design or compare that choice with random teams.", first=True)
    d.h2("Searched, learned and pruned teams")
    d.p("Automated design of agentic systems (ADAS) and AFlow search over agent programs and workflows using scored executions {cite:hu2025adas,zhang2025aflow}, and multi-agent architecture search (MaAS) learns a query-dependent distribution over architectures {cite:zhang2025maas}. A second line learns communication topologies over a given pool of agents: G-Designer builds a communication graph per task with a graph auto-encoder {cite:zhang2025gdesigner}, AgentPrune and AgentDropout remove redundant messages and agents {cite:zhang2025agentprune,wang2025agentdropout}, and ARG-Designer generates the collaboration graph autoregressively {cite:li2026argdesigner}. For software development, EvoMAC revises a team of coding agents using test feedback {cite:hu2025evomac}. All of these methods need scored tasks, training runs, or test feedback, and most start from a given pool of agents. The criterion needs none of these and is applied once per design, so AFlow and MaAS are not run as baselines, as they would use test feedback that the other conditions lack.", first=True)
    d.h2("How many agents?")
    d.p("Zhang {i:et al.} {cite:zhang2026rethinking} recommend evaluating efficiency methods against random and single-agent baselines, and Jwalapuram {i:et al.} {cite:jwalapuram2026illusion} find that automatically generated multi-agent systems often underperform a single agent. Kim {i:et al.} {cite:kim2025scaling} model how agent-system performance depends on coordination structure, model capability, and task properties and report that coordination can hurt on sequential tasks, Li {i:et al.} {cite:li2026scalingbehavior} report that the best number of agents depends on the task and the model, and Bertalanič and Fortuna {cite:bertalanic2026ringelmann} fit a scaling law for effective team size from small pilot runs on reasoning benchmarks. These studies size teams from executions on reasoning or tool-use tasks, whereas this article sizes them from the structure of a software design, before execution. It adopts the random-team and single-agent controls recommended by Zhang {i:et al.} {cite:zhang2026rethinking}.", first=True)
    d.h2("Closest work: cohesion-aware partitioning of code")
    d.p("Co-Coder is the closest work {cite:yang2026cocoder}. It also works before code generation. An LLM turns product specifications and UML class and sequence diagrams into a repository interface blueprint, which a self-critique loop refines. A file-level dependency graph is built from that blueprint, hub files are isolated, and the rest is partitioned with Infomap {cite:rosvall2008infomap}, whose number of groups follows from the partition and can be one. A dependency-aware scheduler with test-driven repair then executes the groups. Design-first operation and the single-agent case are therefore not new. The differences are narrower. Here the unit of assignment is a duty read directly from a supplied class diagram, with no planning call when the design is valid. The team size is chosen by an explicit score over the cuts of one deterministic hierarchy, with an optional per-agent penalty. The evaluation also isolates grouping from size with size-matched and class-atomic random teams, which Co-Coder’s evaluation does not include. Condition G6 applies Infomap to the same duty graph. It is an ablation of the partitioner, not a reimplementation of Co-Coder. Table @@T:cmp@@ compares these approaches with MQ-based modularization and an LLM architect.", first=True)
    d.section_break(2)
    d.table("Closest Approaches to Choosing and Partitioning a Team",
            ["Approach", "Input", "Unit assigned", "How the number of agents is chosen", "Extra LLM planning", "Execution", "Controls reported"],
            [["Bunch / MQ " + cite("mancoridis1998bunch,mitchell2006bunch"), "Existing source code", "Module", "Search for the MQ-best partition", "None (not for agents)", "None", "Not applicable"],
             ["Co-Coder " + cite("yang2026cocoder"), "Specifications and UML, via an LLM-built blueprint", "File", "Infomap after hub isolation; one group possible", "Blueprint generation and self-critique", "Dependency-aware scheduler; test-driven repair", "Sequential, file-parallel, and agent-team baselines"],
             ["LLM architect (CodeTeam " + cite("wang2026codeteam") + "; G8 here)", "Requirements", "File (ownership contract)", "Architect agents propose; a CTO agent selects", "Several calls", "Dependency-aware scheduler; QA repair", "Ablations"],
             ["Infomap on the duty graph (G6 here)", "Supplied class diagram", "Duty", "Infomap; one module possible", "None", "Same as G7", "As G7"],
             ["ObjectGraph-Agent (G7)", "Supplied class diagram", "Duty (whole classes in practice)", "Best MQ cut of one average-linkage hierarchy; k = 1 allowed", "None for a valid design", "Dependency-ordered hand-overs; no repair loop", "Random teams (size-matched and class-atomic), one per class, Infomap, one agent, LLM architect"]],
            [1450, 1400, 1100, 1800, 1100, 1450, 1700], size=16, key="cmp",
            notes="Entries for Co-Coder and CodeTeam summarize the published descriptions, and neither is reimplemented here. G8 is a simplified one-call architect (Section VIII).")
    d.section_break(1)
    d.h2("Software modularization and design generation")
    d.p("MQ and the Bunch tool cluster existing source code into modules {cite:mancoridis1998bunch,mitchell2006bunch}, and responsibility-driven design and class-responsibility-collaborator (CRC) cards assign duties to objects {cite:wirfsbrock1989responsibility,beck1989crc}, which is where the notion of a responsibility used here comes from. Dependency graphs extracted from code also support its comprehension {cite:borowski2024scg}, and a study of open-source projects found that groups of developers rarely match groups of modules, contrary to Conway’s law {cite:kamola2019conway}. Agent-oriented methodologies such as Gaia, Tropos, and Prometheus also assign roles and responsibilities to agents during analysis {cite:wooldridge2000gaia,bresciani2004tropos,padgham2002prometheus}, but by hand and without a rule for the number of agents. NOMAD generates UML class diagrams from natural-language requirements with a multi-agent pipeline {cite:giannouris2025nomad}, one example of producing designs before code.", first=True)

    d.h1("Problem Formulation")
    d.p("This section states the problem precisely: the input (a class diagram), the graph built from it, what a team is, and the quantity that the method tries to keep small, which is the dependency that crosses between agents.", first=True)
    d.p("A {i:domain model} 𝓜 is a class diagram with classes, their methods, and attributes, and typed relations.")
    d.p("{bi:Definition 1 (Duty graph):} The duty graph {i:G}(𝓜) = ({i:V}, {i:W}) has one node, or {i:duty}, per method of each class; a class without methods contributes one {i:state duty}. The symmetric weight {i:W}{sub:uv} ≥ 0 is the sum of four terms: {i:w}{sub:in} if {i:u} and {i:v} belong to the same class; {i:w}{sub:str} if their classes are linked by composition, aggregation, inheritance, or realization; {i:w}{sub:weak} if their classes are linked by association or dependency; and {i:w}{sub:sig} if the signature of {i:u} names the class of {i:v}, or vice versa. Weights are scaled so that max {i:W} = 1.")
    d.p("Weights are undirected, the diagonal is zero, and a graph without edges is left unscaled (all weights zero).")
    d.p("A {i:team} is a partition π = {{i:C}{sub:1}, …, {i:C}{sub:k}} of {i:V}; agent {i:i} owns the duties in {i:C}{sub:i} and the code that implements them. Writing {i:W}({i:C}{sub:i}, {i:C}{sub:j}) for the total weight of edges between groups {i:C}{sub:i} and {i:C}{sub:j}, the {i:cut} of a team is the dependency crossing agent boundaries:")
    d.eq("cut(π) = Σ{sub:i<j} {i:W}({i:C}{sub:i}, {i:C}{sub:j}).", 1)
    d.p("{bi:Pre-execution team sizing:} given only 𝓜, with no code and no scored executions, choose {i:k} and π so that a team of {i:k} agents, each implementing its part, produces correct software at low cost. The choice {i:k} = 1 must be allowed, because splitting is not always beneficial {cite:jwalapuram2026illusion}. Section IV answers this problem with a cheap proxy: it keeps the cut small relative to the cohesion inside each group and lets that trade-off, not a fixed head count, decide {i:k}.")

    d.h1("Method")
    d.p("The method turns the problem of Section III into three steps. It scores every candidate team by MQ, which rewards cohesion inside groups and penalizes coupling between them, and picks the best size (Section IV-A). It compares the chosen team with random teams of the same sizes, whose expected cut has a closed form (Section IV-B). It then states the assumption under which a smaller cut should mean fewer messages between agents (Section IV-C).", first=True)
    d.h2("Criterion")
    d.p("For a team π with group sizes {i:N}{sub:i} = |{i:C}{sub:i}|, let μ{sub:i} be the total weight inside group {i:i} (counted in both orders) and ε{sub:ij} the total weight between groups {i:i} and {i:j}. Following Mancoridis {i:et al.} {cite:mancoridis1998bunch}, the intra-connectivity (cohesion) of group {i:i} is {i:A}{sub:i} = μ{sub:i}/{i:N}{sub:i}{sup:2}, the inter-connectivity (coupling) of groups {i:i} and {i:j} is {i:E}{sub:ij} = ε{sub:ij}/({i:N}{sub:i}{i:N}{sub:j}), and", first=True)
    d.eq("MQ(π) = mean{sub:i} {i:A}{sub:i} − mean{sub:i<j} {i:E}{sub:ij},", 2)
    d.p("where the first mean runs over the {i:k} groups and the second over the {i:k}({i:k}−1)/2 pairs of groups, with MQ(π) = {i:A}{sub:1} when {i:k} = 1. Average-linkage agglomerative clustering on the distance 1 − {i:W} yields a nested family π{sub:1}, …, π{sub:n} with exactly {i:k} groups at level {i:k}. The selected team size is")
    d.eq("{i:k}* = arg max{sub:k} [MQ(π{sub:k}) − λ({i:k}−1)/({i:n}−1)],", 3)
    d.p("with ties broken toward fewer agents. The penalty λ ≥ 0 charges for each extra agent, and the registered default is λ = 0. In summary, the procedure (i) builds the duty graph, (ii) computes the average-linkage cut for every {i:k}, (iii) scores each cut with (3), and (iv) returns {i:k}* and π{sub:k*}, one agent per group.")
    d.p("{bi:Conventions:} Within-group weight is counted in both orders and between-group weight once, as in (2). Ties in the hierarchy follow SciPy’s deterministic order, and ties in (3) go to fewer agents. A design with one duty, or a graph without edges, gets {i:k}* = 1 with zero cut and zero penalty. Equation (3) searches only the nested family of one hierarchy, so π{sub:k*} is the best cut within that hierarchy, not over all partitions. For the 16 designs with at most 10 duties, exhaustive search over all partitions finds a higher MQ in one case (by 0.003). Building the hierarchy takes O({i:n}{sup:2} log {i:n}) time and scoring all {i:n} cuts O({i:n}{sup:3}) in this implementation. On one processor core the procedure took a median of 5 ms on DevBench and 33 ms on RealBench designs, and at most 0.94 s (141 duties). Fig. 1 illustrates the procedure on one DevBench project.")
    d.figure(ROOT / "paper/figures_docx/fig_method.png",
             "The method on the DevBench project stocktrends. (a) Duty graph: each marker is a method (duty), and line width is dependency weight; colors and marker shapes show the three agents of the selected team, and dashed lines are dependencies between agents. (b) MQ of the average-linkage team at every size; the best score selects k* = 3 agents.")
    d.h2("Cost of a random team of the same sizes")
    d.p("A fair control fixes the team sizes and changes only {i:which} duties go together {cite:zhang2026rethinking}. Its expected cut has a closed form.", first=True)
    d.p("{bi:Proposition 1:} Let σ be a uniformly random assignment of the {i:n} duties to groups of fixed sizes {i:N}{sub:1}, …, {i:N}{sub:k}, and let {i:W}{sub:tot} = Σ{sub:u<v} {i:W}{sub:uv} be the total weight over unordered pairs ({i:n} ≥ 2). Then")
    d.eq("E[cut(σ)] = {i:W}{sub:tot} (1 − {i:q}),", 4)
    d.p("where {i:q} = Σ{sub:i} {i:N}{sub:i}({i:N}{sub:i}−1) / ({i:n}({i:n}−1)) is the probability that two given duties fall in the same group.")
    d.p("{i:Proof:} For any pair {i:u} ≠ {i:v}, the probability that both fall in group {i:i} is ({i:N}{sub:i}/{i:n})·(({i:N}{sub:i}−1)/({i:n}−1)), so they are separated with probability 1 − Σ{sub:i} {i:N}{sub:i}({i:N}{sub:i}−1)/({i:n}({i:n}−1)). The result follows from linearity of expectation over edges. ∎")
    d.p("If {i:W}{sub:tot} = 0, the expected cut is zero and a relative reduction is undefined. On all {N:NMulti} multi-agent projects, (4) matches the mean of {N:Draws} sampled random teams to within {N:CFErr}% (Section XIII), which also checks the sampler.")
    d.h2("From cut weight to communication")
    d.p("{bi:Assumption 1 (Locality):} Each unit of dependency weight that crosses agent boundaries causes, in expectation, between {i:a} and {i:b} inter-agent messages (0 < {i:a} ≤ {i:b}), and dependencies inside one agent cause none.", first=True, keep=True)
    d.p("{bi:Proposition 2:} Under Assumption 1, the expected number of inter-agent messages {i:M}(π) satisfies {i:a}·cut(π) ≤ E[{i:M}(π)] ≤ {i:b}·cut(π). Hence, at equal {i:k}, the criterion’s team is expected to need fewer messages than a random team whenever {i:b}·cut(π{sub:k*}) < {i:a}·E[cut(σ)]. The proof follows from linearity of expectation, with the expectation taken over runs and, for σ, over random assignments. Proposition 2 is a conditional bound, not evidence that Assumption 1 holds. In the orchestrator used here, hand-overs follow the dependency edges by construction, so the assumption cannot be tested with its logged messages (Section VI).")

    d.h1("Structural Study on DevBench")
    d.p("Before any agent runs, this section asks what the rule does on real designs, including how often it splits, whether its teams cut less dependency than random teams, and how it compares with simpler policies. {b:Key result:} the rule chooses one agent for half of the DevBench designs, and where it splits, its teams cut 52 to 97% less dependency than random teams of the same sizes without splitting a class. The reason is the structure of class diagrams. Methods of the same class share the strongest edges, so the best cuts fall between classes.", first=True)
    d.h2("Data and pre-set choices")
    d.p("DevBench {cite:li2024devbench}, also released as DevEval, provides {N:NProjects} software projects in Python, C++, Java, and JavaScript, each with a product requirements document, a UML class diagram, an architecture design, and executable tests. The study uses commit {N:DevBenchCommit}. All {N:NProjects} class diagrams parse, and the designs range from {N:DutyMin} to {N:DutyMax} duties. The weights are {i:w}{sub:in} = 1, {i:w}{sub:str} = 0.5, {i:w}{sub:weak} = 0.25 and {i:w}{sub:sig} = 0.5, with λ = 0 and {N:Draws} random teams per project (seed {N:Seed}). These values were fixed before any agent run, and no language model is called in this section. The analysis runs in Python {N:PythonVersion} with NumPy {N:NumpyVersion}.", first=True)
    d.h2("When to split")
    d.p(f"The criterion recommends a single agent for {{N:NSingle}} projects: {single_list} (duty counts in parentheses). For the remaining {{N:NMulti}} it recommends teams of {{N:KMin}} to {{N:KMax}} agents (Table @@T:devbench@@, which also compares each team with one agent per class, denoted GC): {{N:NMultiPython}} Python, {{N:NMultiCpp}} C++, {{N:NMultiJava}} Java, and {{N:NMultiJS}} JavaScript projects. Whether the single-agent recommendations are {{i:correct}} is an empirical question. The pilot covers three projects, and the study in Section VIII confirms them on 14 fresh ones.", first=True)

    # Table I spans both columns
    d.section_break(2)
    short = {"cpp": "C++", "java": "Java", "javascript": "JS", "python": "Py"}
    rows = []
    for p in sorted(multi, key=lambda p: (p["language"], p["project"])):
        x = p["duty"]
        rows.append([p["project"], short[p["language"]], str(x["n_classes"]), str(x["n"]), str(x["k_star"]),
                     "+".join(map(str, x["sizes"])), f'{100 * x["cut_reduction_vs_random"]:.0f}', f'{x["p_random"]:.4f}',
                     f'{x["criterion_mq_minus_gc_mq"]:+.2f}', f'{x["ari_vs_infomap"]:.2f}', f'{x["weight_grid"]["same_k"]}/81'])
    d.table("Projects for Which the Criterion Recommends a Team (k* > 1)",
            ["Project", "Lang.", "Classes", "Duties", "k*", "Group sizes", "Cut reduction (%)", "p", "ΔMQ vs. GC", "ARI vs. Infomap", "Stable k*"],
            rows, [1900, 560, 700, 640, 420, 1250, 1000, 760, 900, 900, 800], size=14, key="devbench",
            notes="Lang.: programming language (Py: Python, JS: JavaScript). Cut reduction: cross-agent dependency of the criterion’s team relative to the mean of 2,000 random teams with the same group sizes. p: one-sided permutation p-value. ΔMQ vs. GC: MQ of the criterion’s team minus MQ of one agent per class. ARI vs. Infomap: adjusted Rand index [{}] with the Infomap partition. Stable k*: weight settings (of 81) that give the same k*.".replace("[{}]", cite("hubert1985ari")))
    d.section_break(1)

    d.figure(ROOT / "paper/figures_docx/fig_cut.png",
             "Cross-agent dependency (cut) of the criterion’s team relative to the mean of 2,000 random teams with the same group sizes (random = 1), for each of the 11 DevBench projects for which the criterion recommends a team. Lower is better.")
    d.h2("Teams cut far less dependency than random teams")
    d.p("For all {N:NMulti} projects, the criterion’s team has {N:CutRedMin}–{N:CutRedMax}% less cross-agent dependency than random teams of equal sizes (median {N:CutRedMedian}%; all p ≤ {N:PMax}; Fig. 2). Any method that optimizes a cohesion score should achieve this, so it is treated as a sanity check rather than as evidence that the teams build better software. Performance is the subject of Section VI.", first=True)
    d.h2("Teams group whole classes")
    d.p("In none of the {N:NProjects} projects does the criterion split a class across agents ({N:NSplitClass}/{N:NProjects}). The duty-level method therefore acts as a principled way of {i:grouping classes}. Its team scores higher MQ than one agent per class (condition GC) in {N:NBeatGC} of {N:NMulti} projects and coincides with it in {N:NEqGC}. Section V-E asks whether the duty level adds anything over grouping whole classes.", first=True)
    d.h2("Simpler policies and community detection")
    d.p("Table @@T:alt@@ compares the criterion with simpler policies on all 22 DevBench and 61 RealBench designs (RealBench is described in Section VII-A). A class-level version of the same hierarchy, which keeps classes atomic and uses the same weights including those inside classes, gives the identical team on all 22 DevBench designs and on 56 of 61 RealBench designs. On these benchmarks, therefore, the duty-level representation adds no observable value over class-level grouping. What is specific to the method is the choice of size along one deterministic hierarchy. Infomap {cite:rosvall2008infomap} gives the identical team on 13 DevBench and 23 RealBench designs, and like the criterion it can return a single module (9 and 12 designs). So community detection can also recommend one agent. Louvain {cite:blondel2008louvain} chooses the same number of agents on 10 DevBench designs and is the only policy that splits a class. Connected components and one agent per class rarely agree with the criterion on either size or grouping.", first=True)
    d.table("Agreement of Simpler Policies With the Criterion",
            ["Policy", "DB same k", "DB same team", "DB one agent", "RB same k", "RB same team", "RB one agent"],
            [["Criterion (G7)", "22", "22", "11", "61", "61", "20"],
             ["Class-level hierarchy", "22", "22", "11", "57", "56", "20"],
             ["Infomap (G6)", "13", "13", "9", "23", "23", "12"],
             ["Louvain", "10", "9", "4", "21", "18", "10"],
             ["One agent per class (GC)", "6", "6", "3", "22", "22", "10"],
             ["Connected components", "9", "9", "15", "18", "18", "10"],
             ["Always one agent", "11", "11", "22", "20", "20", "61"]],
            [1340, 570, 575, 575, 570, 575, 575], size=14, key="alt",
            notes="DB: DevBench (22 designs). RB: RealBench (61 designs). Counts of designs. Same team: adjusted Rand index of 1 with the criterion. Seeded Infomap and Louvain (seed 20261121). Source: results/alternatives/summary.json.")
    d.h2("Robustness")
    d.p("Changing λ ∈ {0.05, 0.1, 0.2} changes {i:k}* in no DevBench design and in 1, 3, and 6 of the 61 RealBench designs, and setting λ = 1 changes it in 3 and 21. At the registered default λ = 0, (3) is therefore a structural heuristic with an optional penalty, not a calibrated token-cost optimizer. Scaling each of the four weights by 0.5, 1, or 1.5 (3{sup:4} = 81 settings) leaves {i:k}* unchanged in {N:WeightStableAll}% of settings on average ({N:WeightStableMulti}% for multi-agent projects, with a mean adjusted Rand index of {N:WeightARIMulti} against the default team). Fig. @@F:mq@@ in the supplementary file shows representative MQ curves. Most have one clear peak, and where a curve has a second peak (redis-cache), the weight grid shows lower stability.", first=True)
    supp_figure(d, "mq", ROOT / "paper/figures_docx/fig_mq.png",
             "MQ of the average-linkage team at each size k for four representative projects; the dashed line marks the selected size k*.")

    d.h2("What the structural results do and do not show")
    d.p("They show that design graphs from a public benchmark have strong cohesive structure, that the criterion finds this structure deterministically and stably, and that it recommends a single agent for half of the projects. They do not show that the recommended teams build better software, which only the agent study can show.", first=True)

    d.h1("Agent Study (Pre-Registered)")
    d.p("This section runs real agents for the first time, on DevBench’s Python projects. {b:Key result:} every condition passed about the same number of tests, so the pilot could compare only cost, and where the rule chose one agent, the single agent used 34 to 90% fewer tokens than the split teams. Correctness did not separate the conditions because most generated programs failed the same tests, mainly through identifiers that the tests use but the design does not name. This floor effect is why the later experiments moved to RealBench.", first=True)
    d.h2("Hypotheses")
    d.p("All thresholds were fixed and recorded in a version-controlled pre-registration file before any agent run.")
    for t in [
        "{b:H1:} On projects with {i:k}* > 1, the criterion’s team (G7) passes more reference tests than a random team of equal sizes (G4) and than one agent per class (GC) at an equal token budget (paired Wilcoxon signed-rank test over tasks, Holm-corrected {cite:holm1979simple}, α = 0.05).",
        "{b:H2:} Across agent pairs, cross-agent dependency weight predicts the number of messages exchanged (Spearman ρ ≥ 0.3, a test of Assumption 1).",
        "{b:H3:} The split or no-split decision ({i:k}* = 1 versus {i:k}* > 1) agrees with the empirically better choice (best single agent versus best team) more often than chance.",
        "{b:H4:} Designs extracted by an LLM from the requirements document give a {i:k}* within one of the gold design’s in at least 70% of projects, and H1 still holds with extracted designs.",
    ]:
        d.p(t)
    d.p("Table @@T:status@@ gives the status of every hypothesis after all experiments, and the original wording is kept above.")
    d.table("Status of the Pre-Registered Hypotheses",
            ["Hypothesis", "Status", "Evidence"],
            [["H1: criterion team passes more tests than G4 and GC", "Not supported", "Pilot: ties on all projects. RealBench: 2 wins, 2 losses, 5 ties (p = 0.44) and 0 wins, 2 losses, 6 ties (Tables @@T:exp2@@, @@T:exp2b@@). Experiment 3: 2 wins, 3 losses against G4 (Section VIII)"],
             ["H2: cut weight predicts messages", "Untestable; withdrawn", "Hand-overs follow the dependency edges by construction, so the correlation would be circular"],
             ["H3: split decision agrees with the better choice", "Not supported overall", "Experiment 3: when k* = 1, one agent beat the split (9 wins, 1 loss; Holm p = 0.024), but the rule’s policy did not beat always using one agent (Holm p = 1.00)"],
             ["H4: extracted designs", "Not run", "Untested"],
             ["Experiment 2 cost: tokens G7/G4 ≤ 1.10", "Met descriptively", "Median ratios 0.73 and 0.59; partly structural (Section VII-E)"]],
            [1820, 910, 2070], size=14, key="status")
    d.h2("Protocol and conditions")
    d.p("Every condition uses the same model, decoding settings, prompt templates, orchestrator, and token cap. Only the division of work changes (Table @@T:conditions@@). Each agent receives the requirements document, the full domain model, the architecture design, and the list of duties it owns, each with an identifier. Agents run in the dependency order of the classes they own, and an agent receives the code already written by the agents it depends on, and each such hand-over is logged as one message together with its size in tokens. Messages are therefore orchestrator hand-overs, not autonomous coordination. Agents mark every implemented duty with its identifier in a code comment, which gives a traceability score. A deterministic merge step assembles the files, and DevBench’s tests score the result in a sandbox from which the reference implementation has been removed.", first=True)
    d.table("Experimental Conditions",
            ["Condition", "Division of work"],
            [["G1", "Single agent, requirements only"], ["G2", "Single agent, requirements and design"],
             ["G3", "Team size and roles proposed by the LLM"], ["G4", "Random team, same group sizes as G7"],
             ["GC", "One agent per class"], ["G5", "Oracle size: best k on development projects"],
             ["G6", "Infomap partition of the same duty graph"], ["G7", "Criterion team ({i:k}*, π{sub:k*})"]],
            [1000, 3800], size=15,
            notes="All conditions use the same model, prompts, orchestrator, and token cap per run. The pilot and Experiments 2 and 2b run G2, G4, GC, G6, and G7. G1 and G5 were not run, and a model-designed team (G3) is run as the LLM architect G8 in Section VIII. When k* = 1, G4 uses the group sizes of GC so that splitting can be compared with not splitting.", key="conditions")
    d.p("{bi:Settings:} The pilot uses " + AG["model_sentence"] + " at temperature 0, at most 8,000 output tokens per call, a cap of 200,000 tokens per run, three runs per condition with different run identifiers, and the gold design. Designs extracted from the requirements (H4) were not run, and a second model family was run on RealBench (Section VII). Every prompt and response is stored with a content hash, and the agent tables are rebuilt from saved results without new model calls. " + AG["hardware"])
    d.p("{bi:Scorer validity:} Before scoring any agent, DevBench’s tests are run against DevBench’s own reference code in the sandbox and against empty code. Of the {N:NRefRan} Python projects that could be run, {N:NRefFull} pass every unit and acceptance test (" + ref_tab + "); a project is scored only if its reference code passes in full and empty code passes nothing. DevBench’s C++ and Java reference code does not build with current compilers (g++ 13, JDK 21), so these projects are scored inside DevBench’s own container image, where their scorer checks are run and reported with their results.")
    d.h2("Results")
    d.p(AG["verification"], first=True)
    d.p(AG["probe"].replace("(Table IV)", "(Table @@T:probe@@)"))
    supp_table(d, "probe", "Single-Agent Model Probe Used to Choose the Pilot Model", ["Model", "Seq. diagram", "Project", "Tests", "Tokens"],
            AG["probe_rows"],
            notes="Condition G2 only, run 0, gold design. The probe was run before any team comparison, with a decision rule fixed in advance.")
    if has_pilot:
        d.p(AG["pilot"].replace("Table V", "Table @@T:pilot@@"))
        supp_figure(d, "pilotfig", ROOT / "paper/figures_docx/fig_pilot.png", "Pilot: tests passed (left) and tokens per run (right) for each condition.")
        supp_table(d, "pilot", "Pilot on DevBench’s Python Projects", ["Project", "Condition", "Agents", "Tests (mean ± SD)", "Runs", "Tokens (mean ± SD)", "Messages", "Note"],
                AG["pilot_rows"],
                notes="Mean ± standard deviation over three runs (run identifiers 0, 1, 2); Runs lists tests passed per run. Identical teams receive identical prompts and cached responses.")
    else:
        d.p(AG["pilot"])
    d.p("{bi:Next study:} The pilot’s floor effect on DevBench led to pre-registered experiments on a recent benchmark whose tests the reference code passes (Section VII) and to the confirmatory study in Section VIII. The C++ and Java projects are part of the structural study only.")
    if (ROOT / "paper/figures_docx/fig_teams.png").exists():
        supp_figure(d, "teamsfig", ROOT / "paper/figures_docx/fig_teams.png", caption="Run 0 on stocktrends. (a, b) Cohesion (diagonal) and coupling (off-diagonal) between agents, as in MQ, for the criterion team and a random team of the same sizes; the classes each agent owns are listed below. (c) Input and output tokens per agent in that run.")

    if AG.get("discussion_pilot"):
        d.h2("What the pilot shows")
        d.p(AG["discussion_pilot"].replace("{bi:What the pilot shows:} ", "").split(" Three changes are therefore proposed")[0] + " The later experiments added further models, token cost as an outcome, and per-project test environments.", first=True)

    d.h1("Experiment 2: RealBench (Pre-Registered)")
    d.p("This section repeats the comparison on RealBench, whose reference code passes its own tests, with two model families. {b:Key result:} the rule’s teams used fewer tokens than random teams of the same sizes, about 27% and 41% fewer with the two models, but did not pass reliably more tests than random teams or one agent, and every team cost more than one agent. Part of the saving is structural. Replaying the runs without a model still gives the rule’s teams fewer tokens, because cohesive groups pass less of each other’s code between agents.", first=True)
    d.h2("Structural study on 61 projects")
    d.p(E2["structural"], first=True)
    d.h2("Tasks and protocol")
    d.p(E2["protocol"], first=True)
    d.h2("Results")
    d.p(E2["results"].replace("Table V", "Table @@T:exp2@@") + " Fig. @@F:exp2fig@@ shows the pass rate of every task and condition and the median tokens per run.", first=True)
    supp_table(d, "exp2", "Experiment 2 on RealBench: Pass Rate per Condition (Agents)", ["Task", "Level", "G2", "G4", "GC", "G6", "G7", "Tokens G7 / G4"],
            E2["table_rows"], notes="Mean pass rate over three runs: tests passed divided by tests that RealBench’s reference code passes in the same sandbox; the number of agents is in parentheses. Tokens: mean per run (Mean row: medians). Model: deepseek-v4.1-flash-1017, temperature 0.")
    d.figure(ROOT / "paper/figures_docx/fig_exp2.png", E2["fig_caption"], key="exp2fig")
    d.p(E2["exploratory"])
    d.h2("Second model family (Experiment 2b)")
    d.p(REV["exp2b"], first=True)
    supp_table(d, "exp2b", "Experiment 2b on RealBench: Pass Rate per Condition (Agents)", ["Task", "G2", "G4", "GC", "G6", "G7", "Tokens G7 / G4"],
            REV["exp2b_rows"], notes="One run per condition. Pass rate as in Table @@T:exp2@@; number of agents in parentheses. Model: nvidia/nemotron-3-ultra-550b-a55b, temperature 0, 8,000 output tokens per call. Seven runs were re-scored from their saved replies after a parser fix (repository log).")
    d.h2("Reanalysis of the cached runs")
    d.p(REV["rean1"], first=True)
    d.section_break(2)
    d.table("Paired Effects of the Criterion’s Team (G7) Against Each Control",
            ["Model", "Control", "Wins / ties / losses", "Mean pass difference [95% CI]", "Median token ratio G7 / control [95% CI]", "G7 cheaper"],
            REV["paired_rows"], [1150, 1350, 900, 1500, 1700, 700], size=14, key="paired",
            notes="CI: confidence interval. Project-level means over runs; intervals from 10,000 paired project bootstrap resamples (seed 20261215). Token ratio: median over projects of the within-project ratio. Source: results/reanalysis/paired_summary.json.")
    d.section_break(1)
    supp_figure(d, "pareto", ROOT / "results/reanalysis/fig_pareto.png", REV["pareto_caption"])
    d.p(REV["rean2"])
    d.p(REV["rean3"])

    d.h2("What Experiments 2 and 2b show")
    d.p(REV["discussion"], first=True)
    d.p(E2["h2_note"])

    d.h1("Registered Confirmatory Study (Experiment 3)")
    d.p("This study separates the two decisions the rule makes, whether to split and into how many agents, on 20 fresh projects with three runs per condition. {b:Key result:} where the rule said one agent, one agent beat the rule’s own two-agent split, but where it said split, its team did not beat one agent, so as a policy the rule was no better than always using one agent. Each extra agent adds interfaces that must match code the agent never saw, and the failure analysis below shows that this is where large teams broke.", first=True)
    d.h2("Design")
    for i, t in enumerate(REV["exp3"][:4]):
        d.p(t, first=(i == 0))
    d.h2("Results")
    _res = REV["exp3"][4].replace("{bi:Results:} ", "")
    _cut = _res.index("{i:Grouping:}")
    d.p(_res[:_cut].rstrip(), first=True)
    d.section_break(2)
    d.table("Experiment 3: Registered Comparisons on 20 Fresh RealBench Projects",
            ["Stratum", "Comparison (A − B)", "Projects", "Wins / losses", "Mean pass difference [90% CI]", "Median token ratio A / B [95% CI]", "Holm p"],
            REV["exp3_rows"], [700, 1900, 650, 750, 1650, 1700, 650], size=14, key="exp3",
            notes="Model gpt-6-luna, three runs per condition, averaged within project. Policy: one agent when k* = 1, the criterion’s team when k* > 1. Holm correction over the four registered superiority tests; other rows are reported without a test. Source: results/experiment_3/summary.json.")
    d.section_break(1)
    d.p(_res[_cut:], first=True)
    d.figure(ROOT / "paper/figures_docx/fig_exp3.png", REV["exp3_fig_caption"], width_in=3.45, key="exp3fig")
    d.h2("Robustness of the registered result")
    d.p(X["robust"], first=True)
    d.table("Robustness of the Registered Result: One Agent Minus the Best Two-Agent Split",
            ["Check", "Estimate", "90% interval", "Note"], X["robust_rows"], [1500, 750, 900, 1650], size=14, key="robust",
            notes="Experiment 3 single-agent stratum (14 projects) unless stated. Share of reference tests passed, project means over runs, project bootstrap with 10,000 resamples (seed 20261215). Sources: results/synthesis, results/experiment_6" + (", and results/experiment_7" if has7 else "") + ".")

    d.h2("Why large teams failed")
    d.p(REV["exp3_diag"].replace("{bi:Why large teams failed (exploratory, not registered):} every", "This analysis is exploratory and was not registered. Every"), first=True)
    d.p(REV["exp3_extra"])
    d.h1("Registered Follow-Up: Contract-First Teams (Experiment 4)")
    d.p("{b:Key result:} giving every agent the same interface contract before it starts did not help. Teams with the contract passed no more tests, failed at integration no less often and, on small designs, did worse. A contract fixes names and signatures but not behavior, data formats, or the order of calls, which suggests that the modules of different agents disagreed on those rather than on names.", first=True)
    d.p(REV["exp4"][0])
    d.p(REV["exp4"][1])
    d.p(REV["exp4"][2].replace("{i:Results:} none", "None"))
    d.section_break(2)
    d.table("Experiment 4: Contract-First Teams on 15 RealBench Projects",
            ["Pool", "Comparison (A − B)", "Projects", "Wins / losses", "Mean difference [90% CI]", "Median token ratio A / B [95% CI]", "Holm p"],
            REV["exp4_rows"], [700, 1900, 650, 750, 1650, 1700, 650], size=14, key="exp4",
            notes="Model gpt-6-luna, three runs per condition, averaged within project. Pool A holds fresh designs with 9 ≤ k* ≤ 20, and pool B the Experiment 2 tasks. Integration: share of a project’s runs that failed because modules did not fit together (classifier of Section VIII-C). Holm correction over Q1–Q3. The last row is descriptive. Source: results/experiment_4/summary.json.")
    d.section_break(1)

    d.h1("Registered Extensions: A Published Baseline" + (", the Two-Agent Cut and a Second Model" if has7 else " and the Two-Agent Cut"))
    d.p(X["exp5_intro"], first=True)
    d.h2("A published multi-agent system: MetaGPT (Experiment 5)")
    for i, t in enumerate(X["exp5"]):
        d.p(t, first=(i == 0))
    d.table("Experiment 5: MetaGPT Against One Agent and the Rule on 20 RealBench Projects",
            ["Comparison (A − B)", "Projects", "Wins / ties / losses", "Mean pass difference [90% CI]", "Median token ratio A / B [95% CI]", "Holm p"],
            X["exp5_rows"], [1500, 600, 700, 1050, 1050, 500], size=14, key="exp5",
            notes="MetaGPT 0.8.1 with its default settings, one run per project, and one agent re-run at the same time three times, both with gpt-6-luna. Policy and rule's team from Experiment 3. Holm correction over the two registered superiority tests (MetaGPT better). The other rows are reported without a test. Source: results/experiment_5/summary.json.")
    supp_table(d, "exp5proj", "Experiment 5 per Project: Pass Rate and Tokens",
               ["Project", "Stratum", "MetaGPT", "One agent", "Policy (Exp. 3)", "Tokens MetaGPT", "Tokens one agent"],
               X["exp5_project_rows"], notes="Pass rate: tests passed divided by tests the reference code passes in the same environment. MetaGPT one run, one agent mean of three runs. The first, rate-limited evaluation run and the file-name rescoring are in results/experiment_5_run1_rate_limited and results/experiment_5_exploratory_repaired.")
    d.h2("The missing two-agent comparison (Experiment 6)")
    d.p(X["exp6"], first=True)
    if has7:
        d.h2("A second model (Experiment 7)")
        d.p(X["exp7"], first=True)

    d.h1("Discussion")
    d.p("This section draws together what all the experiments show in common. It gives a synthesis of the team-versus-one-agent results, the answers to the research questions, and guidance for practitioners. Section XII then sets out the threats to validity and the limits of the study.", first=True)
    d.h2("Synthesis across experiments (exploratory)")
    d.p(REV["synthesis"], first=True)
    d.figure(ROOT / "paper/figures_docx/fig_synthesis.png", REV["synth_caption"], width_in=3.45, key="synth")
    d.p(REV["rbcmp"])
    d.table("Test Pass Rate (%) by RealBench Level: This Study and the RealBench Paper",
            ["Level", "Projects here", "One agent here", "Rule’s policy here", "RealBench best", "RealBench mean"],
            REV["rbcmp_rows"], [700, 750, 800, 850, 850, 850], size=14, key="rbcmp",
            notes="Here: gpt-6-luna, Experiments 3 and 4, mean over projects of tests passed divided by tests the reference code passes in the same sandbox. RealBench: holistic generation, best and mean of six LLMs over all 61 repositories, tests passed divided by all tests (Table 5 of " + cite("li2026realbench") + "). The figures are not directly comparable.")
    d.p(X["efficiency"])
    supp_table(d, "eff", "Run Time and Token Split, Team or System Against One Agent (Exploratory)",
               ["Exp.", "Comparison", "Projects", "Median minutes per run (A / one agent)", "Time ratio [95% CI]", "Input-token ratio", "Output-token ratio"],
               X["eff_rows"], notes="From GitHub Actions log timestamps (wall-clock per run, including model calls, merging, and tests; runs answered from the cache left out) and the result files. Ratios are medians over projects of A divided by one agent, with a bootstrap interval where there are at least 5 projects. The LLM architect of Experiment 3 is omitted because too few of its runs could be timed. For any token prices, A's cost relative to one agent lies between the input- and output-token ratios. Not registered. Source: results/synthesis/efficiency_summary.json.")
    d.table("Predicting Where a Split Pays: The Graph Rule Against Simple Rules (Post Hoc)",
            ["Rule (one agent if)", "One agent (C)", "Accuracy (C)", "One agent (D)", "Pass − always one (D)"],
            REV["detector_rows"], [1150, 750, 1100, 750, 1250], size=16, key="detector",
            notes="C: the 17 Experiment 3 projects with a two-agent cut; label: one agent at most 0.10 below the cut. D: all 35 gpt-6-luna projects; a split uses the criterion’s team (k* > 1) or the two-agent cut (k* = 1). Thresholds t chosen by leave-one-project-out. Brackets: 90% project-bootstrap intervals. This check was not registered.")
    d.p(REV["detector"])
    d.h2("Answers to the research questions")
    d.p("{i:RQ1, structure.} Supported. On every DevBench design it splits, the rule’s team cut 52–97% less cross-agent dependency than random teams of the same sizes (median 78%), and on both benchmarks it kept every class with one agent, which duty-level random teams never did (Sections V and VII). The duty graph therefore does what software-engineering theory asks of a decomposition. What it does not do is turn that structure into better agent teams (RQ3).", first=True)
    d.p(REV["exp3_discussion"])
    d.p(REV["rq2_discussion"])
    d.p(REV["exp4_discussion"])
    d.h2("Guidance for practitioners")
    d.p("For programs of the size studied here (up to 95 duties), the results suggest five steps for anyone who uses coding agents.", first=True)
    for t in [
        "1) Start with one agent. With all four models, no team that the rule recommended reliably passed more tests than one agent given the whole design, and a published role-based system did much worse.",
        "2) Count tokens as well as tests. Over the 21 team projects run with gpt-6-luna, the recommended teams used a median 2.5 times as many tokens as one agent, so a team has to earn its extra cost.",
        "3) Test any team-sizing method against one agent at the same budget, and also against random teams of the same size and a simple size rule. Without these controls a method can look useful where one agent would have done as well.",
        "4) If the work is split, test the assembled program and not only each part. Most team failures came from modules that did not fit together, and giving every agent the same interface contract did not prevent this.",
        "5) Prefer simple checks. The design-graph rule was right when it said one agent, but simple size rules did no worse at predicting where splitting pays, and they cost nothing to compute or to explain.",
    ]:
        d.p(t)
    d.h1("Threats to Validity and Limitations")
    d.p("This section lists what could limit the conclusions, grouped by the usual kinds of validity, and the limits of scope that follow from the benchmarks and models used.", first=True)
    _thr = "{i:Internal validity:} In Experiments 2 and 2b, at temperature 0, repeated runs of the same team were usually identical, so repeats are not independent, and Experiment 2b ran each condition once. In Experiments 3 and 4 the deployment did not accept a temperature, so runs are samples at the model’s default setting. Identical teams of one condition were run three times and averaged, and the project is the unit of analysis throughout. A token-ceiling counting error during Experiment 3 affected no run (prereg/deviations.md). {i:Construct validity:} correctness is measured with DevBench’s own tests and traceability with duty comments, which may undercount duties implemented without a comment. {i:External validity:} DevBench projects are small (at most {N:DutyMax} duties) and use gold designs written together with the reference code, and RealBench diagrams are extracted from existing code. The results therefore concern sizing before code generation given a supplied design, not designs produced before any implementation, and H4 was not run. Agent results are for Python only, and the other languages enter the structural study only. The agent projects have at most 95 duties. With gpt-6-luna one agent never exhausted its output budget, but with DeepSeek V4.1 Flash in Experiment 7 it often did, so the results do not cover systems too large for one agent’s reply. Unlike Co-Coder and CodeTeam, the orchestrator has no test-driven repair loop, so absolute pass rates are not comparable with theirs. {i:Conclusion validity:} Experiment 4 has 15 projects, and its pool B was seen before with other models (two of its tasks also with this model in the development gate of Experiment 3), so only its 7 fresh designs are fully independent of earlier experiments. Experiments 2 and 2b have 9 and 8 projects, well below the roughly 36 that the power analysis gives for H1. Experiment 3 has 14 single-agent but only 6 team projects, because the team stratum was exhausted, and 3 of its projects score zero in every condition. Its one significant result is a registered test. Experiment 5 ran MetaGPT once per project, because of its token use, with its default settings, and its files had to be mapped onto each project's layout, which it was not designed for, although repairing its file names changed little. Experiment 6 is descriptive, with three projects. " + ("Experiment 7 used a free model tier, whose serving details the gateway does not disclose, and it kept the answer limit of Experiment 3, which proved too short for one agent with that model. " if has7 else "") + "The failure analysis is exploratory, and team size is confounded with project size except within the two largest designs. Non-significance is not evidence of equal correctness, so intervals are reported (Table @@T:paired@@). " + REV["mde_note"] + " The synthesis in Section XI-A pools experiments with different models and tasks, and pool B of Experiment 4 reuses the Experiment 2 tasks, so that synthesis is descriptive only. Requirement sets of the kind used by NOMAD {cite:giannouris2025nomad} remain future work. DesBench {cite:he2026desbench}, which pairs requirements with hand-made design models and tests for 30 Java projects, would avoid designs extracted from code, but its data were not available to us and the agent harness covers Python only. " + AG["threat_extra"] + " " + E2["threat"]
    # place the benchmark-specific items with construct and external validity, not after conclusion validity
    _nomad = _thr[_thr.index(" Requirement sets of the kind used by NOMAD"):_thr.index(AG["threat_extra"])]
    _thr = _thr.replace(_nomad, " ").replace(" " + AG["threat_extra"] + " " + E2["threat"], "")
    _thr = _thr.replace(" {i:External validity:}", " " + AG["threat_extra"] + " {i:External validity:}")
    _thr = _thr.replace(" {i:Conclusion validity:}", _nomad.rstrip() + " " + E2["threat"] + " {i:Conclusion validity:}")
    for _lab, _txt in re.findall(r"\{i:(Internal validity|Construct validity|External validity|Conclusion validity):\} (.*?)(?=\{i:(?:Internal|Construct|External|Conclusion) validity:\}|$)", _thr, re.S):
        d.h2({"External validity": "External validity and scope"}.get(_lab, _lab))
        _t = _txt.strip()
        d.p(_t[0].upper() + _t[1:], first=True)
    d.h2("Weights and contamination")
    d.p("Edge weights are set by hand. The 81-setting grid shows that {i:k}* is stable in most settings but not all, so both the default and the full grid are reported and nothing is tuned on test projects. DevBench and RealBench are public and may appear in model training data. Comparing conditions with each other controls for memorization only if it affects them equally, which cannot be guaranteed because each agent sees a different part of the design. DevBench is a preprint and RealBench appeared at FSE 2026 {cite:li2026realbench}. Both are used only as data (designs, requirements, and tests), their reference code was run against their own tests before any agent run and only tasks that pass were used, and no claim from either paper is relied on.", first=True)

    supp_table(d, "models", "Model Identifiers, Settings, and Run Dates of Every Agent Experiment",
               ["Experiment", "Model identifier sent", "Served through", "Temperature", "Output cap per call", "Runs per condition", "Results recorded"],
               [["Pilot (1, 1b)", "alibaba/qwen3-coder-30b-a3b", "Vercel AI Gateway", "0", "8,000", "1", "22–23 Nov 2026"],
                ["2", "deepseek/deepseek-v4.1-flash-1017 (reasoning off)", "Vercel AI Gateway", "0", "8,000", "3", "23 Nov 2026"],
                ["2b", "nvidia/nemotron-3-ultra-550b-a55b", "NVIDIA API catalog", "0", "8,000", "1", "24 Nov 2026"],
                ["3, 4", "gpt-6-luna (reasoning effort low)", "Azure OpenAI", "default (not accepted)", "16,000", "3", "16–17 Dec 2026"],
                ["5", "gpt-6-luna, also inside MetaGPT 0.8.1", "Azure OpenAI (MetaGPT through a local relay)", "default (not accepted)", "16,000", "3 (one agent), 1 (MetaGPT)", "30 Dec 2026 – 1 Jan 2027"],
                ["6", "gpt-6-luna (reasoning effort low)", "Azure OpenAI", "default (not accepted)", "16,000", "3", "31 Dec 2026"],
                ["7", "deepseek/deepseek-v4.1-flash-1214-free", "TokenRouter", "0", "16,000", "3", "1 Jan 2027"]],
               notes="From prereg/plan.yaml, the result files and their commit dates in the repository. The pilot ran on Google Colab (Python 3.13). Experiments 2b to 7 ran on GitHub-hosted ubuntu-24.04 runners (workflows in .github/workflows). Hardware beyond the runner type was not recorded. Each model’s reply carries the identifier the provider returned, which is kept with every cached response.")
    d.h1("Reproducibility and Software")
    d.p("The cached reanalysis (Section VII-E) is generated by scripts/reanalyse_cached.py and the comparison with simpler policies by scripts/structural_alternatives.py. Experiments 3 to 7 are analyzed by scripts/analyse_exp3.py to scripts/analyse_exp7.py (Experiment 6 by scripts/analyse_exp6.py), each written before any call of its experiment, and MetaGPT runs through scripts/run_metagpt.py and the relay scripts/llm_relay.py. Model identifiers, settings, and run dates of every agent experiment are listed in Table @@T:models@@. The supplementary analyses, failure analysis, and figure of Experiment 3 are produced by scripts/exp3_supplementary.py, scripts/diagnose_exp3.py and scripts/make_exp3_figure.py, and the exploratory synthesis of Section XI-A by scripts/synthesis_analyses.py and scripts/make_synthesis_figure.py, all from the saved results. Every number in Sections V and VI is generated by scripts/make_paper_assets.py from results/structural.json and results/reference_tests.json, and every number in Section VII by scripts/make_exp2_assets.py from results/experiment_2/ and results/realbench_table.csv. The command bash reproduce.sh fetches DevBench at commit {N:DevBenchCommit}, runs the unit tests, and regenerates all results. Two runs in the authors’ environment give byte-identical output. A fresh clone in a new environment rebuilds the Experiment 3 analyses and the generated text of Sections VIII to XII and XIV byte for byte, but no independent person has yet repeated this. Agent runs store every prompt and response with its hash, so the agent tables can be rebuilt without calling any model. The stored responses of the DevBench runs are released. For the RealBench experiments the per-run result files (scores, tokens, and failure classes) are released, but the prompts and responses are not, because they contain RealBench project text that is not redistributed here. The pre-registration file and its version-control tag are part of the released code. Every domain model is validated before sizing: it must declare at least one class with methods, and every relationship must connect declared classes. A design extracted by an LLM that fails these checks is returned to the model with the list of problems, for up to two repairs. Mermaid diagrams are parsed tolerantly. The repository documents every rule used by these checks.", first=True)
    rr = []
    for r in REFT:
        name = r["project"].split("/")[1]
        if "status" in r:
            rr.append([name, "skipped here", "5/13 on Colab (unit + acceptance)"])
            continue
        cells = []
        for k in ("unit_test", "acceptance_test"):
            t = r.get(k)
            cells.append("–" if t is None else f"{t['passed']}/{t['passed'] + t['failed'] + t['errors']}")
        rr.append([name, *cells])
    supp_table(d, "devref", "DevBench Reference Code Tested Against Its Own Tests (Python)", ["Project", "Unit tests", "Acceptance tests"],
            rr,
            notes="Fresh virtual environment per project, with coverage flags removed. TextCNN needs a model download that this build environment blocks. On Google Colab, its reference code passes 5 of 13 tests, so it is excluded from the pilot.")

    LG = json.loads((ROOT / "results/synthesis/ledger_summary.json").read_text())
    lrows = [[x["experiment"], str(x["registered"]), str(x["analysed"]), str(x["excluded"]), str(x["development_only"]),
              ", ".join(x["plan_tags"]), x["model"], str(x["runs"]),
              str(x["failed_runs"]), str(x["budget_stops"])] for x in LG]
    supp_table(d, "ledger", "Run Ledger of Every Experiment",
               ["Experiment", "Registered", "Analysed", "Excluded", "Dev. only", "Tags", "Model", "Runs",
                "Failed", "Cap stops"], lrows,
               notes="Settings: " + "; ".join(f"Experiment {x['experiment']}: {x['settings']}" for x in LG if x["settings"]) + ". Exclusions, all made before any model call: " + "; ".join(
                   f"Experiment {x['experiment']}: " + ", ".join(f"{v} {k}" for k, v in x["exclusion_reasons"].items())
                   for x in LG if x["exclusion_reasons"]) + ". Notes: " + "; ".join(
                   f"Experiment {x['experiment']}: {x['note']}" for x in LG if x["note"]) +
               ". One row per project and experiment: results/synthesis/run_ledger.csv (scripts/make_ledger.py).")


    d.h1("Conclusion and Future Work")
    d.p(REV["conclusion"], first=True)

    d.h1("Datasets and Code", numbered=False)
    d.p("{i:Code and results of this study:} all code, the pre-registration file with its dated amendments and release tags (prereg-v1 to prereg-v1.21 for the experiments reported here), per-run result files, the prompts and model responses of the DevBench runs, and generated tables and figures are available at https://github.com/wijayasekarageyashmithadilshan-dot/objectgraph-agent. The version used for this article is archived on Zenodo {cite:dilshan2026zenodo}, and every number in it is produced by the code at repository tag " + PAPER_TAG + ". Running bash reproduce.sh regenerates every structural result, and the agent tables are rebuilt offline from the released result files.", first=True)
    d.p("{i:Supplementary material:} the model probe, the pilot results, the per-task results of Experiments 2 and 2b, the per-project results of Experiment 5, the model identifiers and settings of every agent experiment, the DevBench reference-code check, run times and token splits, a run ledger of every experiment, and four side figures are Tables S1 to S9 and Figs. S1 to S4 in the supplementary file of this article.")
    d.p("{i:DevBench} {cite:li2024devbench} provides the 22 designs of the structural study and the pilot, with data under CC BY 4.0 and code under Apache 2.0. It is used at commit {N:DevBenchCommit} of the public repository https://github.com/open-compass/DevBench.")
    d.p("{i:RealBench} {cite:li2026realbench} provides the 61 designs and the projects of Experiments 2, 2b, 3, and 4. Its license does not permit redistribution, so the repository contains only project names, counts, and results, together with the script that downloads the benchmark from its authors.")
    d.p("{i:Software:} the analysis uses Python with NumPy, SciPy, NetworkX, and Infomap {cite:rosvall2008infomap}, and the comparison policies also use Louvain {cite:blondel2008louvain}. Versions are pinned in the repository.")
    d.h1("Ethics Statement", numbered=False)
    d.p("This study did not involve human participants, animals, or personal data. All code written by the models was run in isolated sandboxes only.", first=True)
    d.h1("Conflict of Interest", numbered=False)
    d.p("The authors declare no competing interests.", first=True)
    d.h1("Use of Generative AI Tools", numbered=False)
    d.p("Generative AI was used in two roles, both reported here.", first=True)
    d.p("{i:As the object of study:} the coding agents in Sections VI to X are large language models. Qwen3-Coder-30B-A3B was used in the pilot, DeepSeek V4.1 Flash in Experiment 2, NVIDIA Nemotron 3 Ultra in Experiment 2b, gpt-6-luna on Azure OpenAI in Experiments 3 to 6 (in Experiment 5 also inside MetaGPT 0.8.1)." + (" DeepSeek V4.1 Flash (snapshot 1214) was used through TokenRouter in Experiment 7." if has7 else "") + " Their settings are given with each experiment, and all prompts and responses are released with the code.")
    d.p("{i:As a research assistant:} Claude (Anthropic, including Claude Opus 5.5) {cite:anthropic2026claude} was used from November 2026 to January 2027. It wrote first drafts of the experiment and analysis code (the objectgraph package and the scripts in the repository), the pre-registration amendments, and the figure scripts. It also helped to check the manuscript format. Every number in this article is produced by the released code from the released results, not written by the assistant. By part: in Sections I to III and XI to XIV it drafted text that the authors revised. In Sections IV to X it drafted the code, the analysis scripts, and the text, all checked by rerunning the code. In the supplementary file the tables are generated by code. For the references it searched the literature and checked formats, and each reference was then checked by the authors against its publisher record. The authors designed the study, made every pre-registration and analysis decision, checked all code, results, and references, and are fully responsible for the article.")
    d.h1("Acknowledgment", numbered=False)
    d.p("The authors thank Prof. Roshan Ragel and Dr. Haritha Thilakarathna for their comments on the research. In line with IEEE policy, the use of AI-generated content is disclosed here: Claude (Anthropic) {cite:anthropic2026claude} drafted code and text in Sections I to XIV, which the authors revised and checked, as described in the section Use of Generative AI Tools.", first=True)
    return {}


def build(template: Path, out: Path) -> None:
    global NUMS
    NUMS = {k: v.replace("{,}", ",") for k, v in re.findall(r"\\newcommand\{\\(\w+)\}\{(.*?)\\xspace\}",
                                                          (ROOT / "paper/generated/numbers.tex").read_text())}
    S = json.loads((ROOT / "results/structural.json").read_text())
    REFT = json.loads((ROOT / "results/reference_tests.json").read_text())
    ORDER.clear()

    tmp = Path(tempfile.mkdtemp())
    with zipfile.ZipFile(template) as z:
        z.extractall(tmp)
    W = tmp / "word"
    xml = (W / "document.xml").read_text(encoding="utf-8")
    head = xml[: xml.index("<w:body>") + len("<w:body>")]
    tail_sect = re.search(r"<w:sectPr\b(?:(?!<w:sectPr\b).)*</w:sectPr>\s*</w:body>", xml, re.S).group(0)
    paras = re.findall(r"<w:p[ >].*?</w:p>", xml[xml.index("<w:body>"):], re.S)

    d = Doc()
    build_content(d, S, REFT)
    def _resolve(x: str) -> str:
        x = re.sub(r"@@T:(\w+)@@", lambda m: d.tkeys[m.group(1)], x)
        return re.sub(r"@@F:(\w+)@@", lambda m: str(d.fkeys[m.group(1)]), x)
    d.body = [_resolve(x) for x in d.body]
    write_supplement(out.with_name(out.stem + "_Supplementary.docx"), _resolve)

    # ---- front matter (template paragraphs 0-11 rewritten)
    front = []
    front.append(paras[0])   # date of publication line (filled by IEEE)
    front.append(paras[1].replace("ACCESS.2024.Doi Number", "ACCESS.2026.Doi Number") if "Doi Number" in paras[1] else paras[1])
    front.append('<w:p><w:pPr><w:pStyle w:val="PaperTitle"/></w:pPr>' + runs(
        "ObjectGraph-Agent: Is One Coding Agent Enough? Pre-Registered Tests of Team Sizing From UML Class Diagrams") + "</w:p>")
    front.append('<w:p><w:pPr><w:pStyle w:val="AU"/><w:spacing w:after="0"/></w:pPr>' + runs(
        "Yashmitha Dilshan{sup:1}, Achala Aponso{sup:2}, (Member, IEEE), Lakshika Chandradeva{sup:3}, and Maninda Edirisooriya{sup:1}") + "</w:p>")
    front.append('<w:p><w:pPr><w:pStyle w:val="PI"/><w:spacing w:after="0"/><w:ind w:firstLine="0"/></w:pPr>' + runs(
        "{sup:1}School of Computing, Informatics Institute of Technology, 57 Ramakrishna Road, Colombo 00600, Sri Lanka (e-mail: yashmitha.20211432@iit.ac.lk; maninda.e@iit.ac.lk)") + "</w:p>")
    front.append('<w:p><w:pPr><w:pStyle w:val="PI"/><w:spacing w:before="0" w:after="0"/><w:ind w:firstLine="0"/></w:pPr>' + runs(
        "{sup:2}School of Electrical Engineering, Computing and Mathematical Sciences, Curtin University, Bentley, WA 6102, Australia (e-mail: achala.aponso@curtin.edu.au)") + "</w:p>")
    front.append('<w:p><w:pPr><w:pStyle w:val="PI"/><w:spacing w:before="0" w:after="0"/><w:ind w:firstLine="0"/></w:pPr>' + runs(
        "{sup:3}School of Computing, Dublin City University, Dublin 9, Ireland (e-mail: lakshika.chandradeva2@mail.dcu.ie)") + "</w:p>")
    front.append('<w:p><w:pPr><w:pStyle w:val="PI"/><w:spacing w:before="120" w:after="0"/><w:ind w:right="1598" w:firstLine="0"/></w:pPr>' + runs(
        "Corresponding authors: Yashmitha Dilshan (e-mail: yashmitha.20211432@iit.ac.lk) and Lakshika Chandradeva (e-mail: lakshika.chandradeva2@mail.dcu.ie).") + "</w:p>")
    front.append('<w:p><w:pPr><w:pStyle w:val="FootnoteText"/><w:spacing w:after="240"/><w:ind w:firstLine="0"/></w:pPr>' + runs(
        "This work did not receive any specific funding.") + "</w:p>")
    E2 = json.loads((ROOT / "paper/generated/exp2.json").read_text())
    E2["protocol"] = E2["protocol"].replace("Seventeen projects qualify; ", "Seventeen projects qualify, and ").replace(" are unusable because", " of them are unusable because")
    abstract = plain(REV["abstract"])
    front.append('<w:p><w:pPr><w:pStyle w:val="Abstract"/></w:pPr><w:r><w:rPr><w:rStyle w:val="H5CharChar"/></w:rPr><w:t>ABSTRACT</w:t></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r>' + runs(abstract) + "</w:p>")
    front.append('<w:p><w:pPr><w:pStyle w:val="IT"/></w:pPr><w:r><w:rPr><w:rStyle w:val="H5CharChar"/></w:rPr><w:t>INDEX TERMS</w:t></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r>' + runs(
        "Graph partitioning, large language models, multi-agent systems, pre-registration, software design, software modularization") + "</w:p>")
    # end of the single-column title section: logo header/first footer on page 1, running header/footer after
    title_sect = paras[11].replace('<w:headerReference w:type="default" r:id="rId9"/><w:footerReference w:type="default" r:id="rId10"/>',
        '<w:headerReference w:type="default" r:id="rId12"/><w:footerReference w:type="default" r:id="rId13"/>'
        '<w:headerReference w:type="first" r:id="rId9"/><w:footerReference w:type="first" r:id="rId10"/>')
    title_sect = title_sect.replace('<w:docGrid w:linePitch="360"/></w:sectPr>', '<w:titlePg/><w:docGrid w:linePitch="360"/></w:sectPr>')
    assert 'w:type="first"' in title_sect and "<w:titlePg/>" in title_sect
    front.append(title_sect)

    # ---- body: first section break carries the running header/footer
    body = d.body

    # references + biographies
    refs = [d_ for d_ in []]
    ref_xml = [para("H1", "REFERENCES")]
    for k in ORDER:
        ref_xml.append(para("References", REFS[k]))
    unused = [k for k in REFS if k not in ORDER]
    if unused:
        raise SystemExit(f"references never cited: {unused}")
    photos = [ROOT / "paper/photos/dilshan.png", ROOT / "paper/photos/aponso.png", ROOT / "paper/photos/chandradeva.png", ROOT / "paper/photos/edirisooriya.png"]
    ph = [d.photo(x, i + 1) if x.exists() else "" for i, x in enumerate(photos)]
    # Clear space above each biography. A fixed-height empty paragraph is used rather than space-before on the
    # biography itself, because the photo is anchored to the top of its paragraph: space-before would push the
    # text down beside the photo and leave no gap above the photo.
    def gap(twips: int) -> str:
        return (f'<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="{twips}" w:lineRule="exact"/>'
                '<w:rPr><w:sz w:val="2"/></w:rPr></w:pPr></w:p>')
    GAP_REFS, GAP_BIOS = gap(360), gap(300)  # 18 pt after the references, 15 pt between biographies
    bios = [
        GAP_REFS +
        '<w:p><w:pPr><w:pStyle w:val="AUBios"/><w:spacing w:before="0" w:after="0"/></w:pPr>' + ph[0] +
        '<w:r><w:rPr><w:rStyle w:val="AUBiosbd"/></w:rPr><w:t>YASHMITHA DILSHAN</w:t></w:r>' + runs(
            " is currently pursuing the B.Sc. degree in computer science at the Informatics Institute of Technology, Colombo, Sri Lanka, in collaboration with the University of Westminster, London, U.K., with expected graduation in 2027. His research interests include large language model agents, multi-agent systems for software engineering, human–computer interaction, and the reproducible evaluation of machine learning.") + "</w:p>",
        GAP_BIOS +
        '<w:p><w:pPr><w:pStyle w:val="AUBios"/><w:spacing w:before="0" w:after="0"/></w:pPr>' + ph[1] +
        '<w:r><w:rPr><w:rStyle w:val="AUBiosbd"/></w:rPr><w:t>ACHALA APONSO</w:t></w:r>' + runs(
            " (Member, IEEE) received the B.Sc. (Hons.) degree in software engineering from the University of Westminster, U.K., the M.Sc. degree in artificial intelligence (AI) from the University of Moratuwa, Sri Lanka, and the Ph.D. degree from Edith Cowan University, Australia, in 2011, 2018, and 2026, respectively. He is currently a Sessional Academic with Curtin University and also teaches at Academies Australasia Polytechnic and Kaplan Business School, Perth, Australia. He was previously a Senior Lecturer with IIT. His research interests include personalized machine learning, multimodal affective computing, trustworthy large language model systems, and AI-augmented software engineering. He received the President’s Award for Scientific Research Publication, and his early work was cited as prior art in two Nissan Motor Co. patents.") + "</w:p>",
        GAP_BIOS +
        '<w:p><w:pPr><w:pStyle w:val="AUBios"/><w:spacing w:before="0" w:after="0"/></w:pPr>' + ph[2] +
        '<w:r><w:rPr><w:rStyle w:val="AUBiosbd"/></w:rPr><w:t>LAKSHIKA CHANDRADEVA</w:t></w:r>' + runs(
            " received the B.Eng. degree in software engineering and the M.Sc. degree in cyber security and forensics from the University of Westminster, U.K. She is currently a Ph.D. Researcher in computer applications with Dublin City University, Ireland, studying security and regulatory compliance for medical devices in EU digital health. She has more than nine years of experience in information security, most recently as a Senior Consultant with Virtusa, and is a National Committee Member of the National Standards Authority of Ireland.") + "</w:p>",
        GAP_BIOS +
        '<w:p><w:pPr><w:pStyle w:val="AUBios"/><w:spacing w:before="0" w:after="0"/></w:pPr>' + ph[3] +
        '<w:r><w:rPr><w:rStyle w:val="AUBiosbd"/></w:rPr><w:t>MANINDA EDIRISOORIYA</w:t></w:r>' + runs(
            " received the B.Sc.Eng. degree (Hons.) in computer science and engineering and the M.B.A. degree in management of technology from the University of Moratuwa, Sri Lanka, in 2011 and 2019, respectively. He is currently a Senior Lecturer with the School of Computing, Informatics Institute of Technology (IIT), Sri Lanka, where he teaches machine vision and applied artificial intelligence (AI). From 2011 to 2023, he held engineering and technical leadership roles at WSO2, most recently as an Associate Technical Lead. His research interests include trustworthy and explainable AI, machine learning, generative and agentic AI, natural language processing, and computer vision. He is an Associate Member of the Institution of Engineers, Sri Lanka, and a Corporate Life Member of the Radio Society of Sri Lanka.") + "</w:p>",
    ]
    final_sect = re.sub(r"<w:(header|footer)Reference[^>]*/>", "", tail_sect.replace("</w:body>", ""))
    newxml = head + "".join(front) + "".join(body) + "".join(ref_xml) + "".join(bios) + final_sect + "</w:body></w:document>"
    (W / "document.xml").write_text(newxml, encoding="utf-8")

    # numbering: per-section H2 restarts
    num = (W / "numbering.xml").read_text(encoding="utf-8")
    last = num.rindex("</w:num>") + len("</w:num>")          # <w:num> must follow the last existing <w:num>
    num = num[:last] + "".join(d.new_nums) + num[last:]
    (W / "numbering.xml").write_text(num, encoding="utf-8")

    for f in W.glob("footer*.xml"):
        f.write_text(f.read_text(encoding="utf-8").replace("VOLUME XX, 2017", "VOLUME XX, 2026"), encoding="utf-8")
    # running header text and page-number field in the body footer
    hdr = (W / "header2.xml").read_text(encoding="utf-8")
    hdr = hdr.replace("<w:t>Author Name</w:t>", "<w:t>Y. Dilshan et al.</w:t>")
    hdr = hdr.replace("<w:t>Preparation of Papers for IEEE Access (February 2017)</w:t>",
                      "<w:t>ObjectGraph-Agent</w:t>")
    (W / "header2.xml").write_text(hdr, encoding="utf-8")
    ftr = (W / "footer2.xml").read_text(encoding="utf-8")
    ftr = ftr.replace("<w:t>2</w:t>", '</w:r><w:fldSimple w:instr=" PAGE "><w:r><w:t>2</w:t></w:r></w:fldSimple><w:r>', 1)
    (W / "footer2.xml").write_text(ftr, encoding="utf-8")

    # images
    rels = (W / "_rels/document.xml.rels").read_text(encoding="utf-8")
    add = ""
    for rid, png in d.images:
        name = f"objgraph_{png.name}"
        shutil.copy(png, W / "media" / name)
        add += f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{name}"/>'
    (W / "_rels/document.xml.rels").write_text(rels.replace("</Relationships>", add + "</Relationships>"), encoding="utf-8")

    # core properties
    core = tmp / "docProps/core.xml"
    if core.exists():
        c = core.read_text(encoding="utf-8")
        c = re.sub(r"<dc:title>.*?</dc:title>", "<dc:title>ObjectGraph-Agent: Is One Coding Agent Enough? Pre-Registered Tests of Team Sizing From UML Class Diagrams</dc:title>", c)
        c = re.sub(r"<dc:creator>.*?</dc:creator>", "<dc:creator>Yashmitha Dilshan</dc:creator>", c)
        core.write_text(c, encoding="utf-8")

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    subprocess.run(["zip", "-XrDyq", str(out.resolve()), "."], cwd=tmp, check=True)
    shutil.rmtree(tmp)
    print(f"wrote {out} with {len(ORDER)} references, {d.fig} figures, {d.tab} tables")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", default=str(ROOT / "paper/ObjectGraph-Agent_IEEE-Access.docx"))
    a = ap.parse_args()
    build(Path(a.template), Path(a.out))
