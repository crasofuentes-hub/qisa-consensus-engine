# Typeset research note

[main.tex](main.tex) is a short LaTeX summary of the fixed-case argument and the eleven conflict cases. ARXIV_COMMENTS.txt contains draft submission metadata. This directory alone establishes no publication or peer review. The [technical note](../paper/PAPER.md) links the current claims to their tests.

With a local TeX installation run the following twice in this directory to resolve the table reference.

```sh
pdflatex -no-shell-escape -halt-on-error main.tex
```
