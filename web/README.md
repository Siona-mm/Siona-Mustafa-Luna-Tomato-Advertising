# Luna Tomato viewer (React + TypeScript)

Static viewer for the saved solution. It reads `public/solution.json`, which `export_solution.py` creates from `best_x.npy`.

```
python export_solution.py     (from the project root, with the luna environment)
cd web
npm install
npm run dev                   (http://localhost:5173)
npm run build                 (writes to ../docs)
npm run typecheck
```

`npm run build` writes `index.html` and `assets/` into `../docs` and copies `solution.json` there. It does not delete other files in `docs`.
