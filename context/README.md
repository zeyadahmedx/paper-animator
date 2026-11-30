# context/

Create a project folder with `./animator new my-paper` and drop all raw source materials inside it, for example:

```text
context/
└── my-paper/
    ├── paper.tex
    ├── sections/
    ├── figures/
    ├── paper.pdf
    └── model.py
```

Then ask your agent in plain English (*"Create a narrated video for my-paper"*) or run step-by-step:
1. `/create-script my-paper`
2. `/generate-video my-paper`
3. `/add-voice my-paper`
