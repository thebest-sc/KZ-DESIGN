# KZ Design

**A lightweight 3D CAD modeling application built with Python, PySide6 and OpenGL.**

KZ Design is an experimental desktop CAD project focused on providing an accessible 3D modeling workspace with a clean, Fusion-inspired interface.

## Features

- **3D Viewport** – Interactive 3D workspace.
- **Primitive Objects** – Create cubes, spheres, cylinders and planes.
- **Sketching Tools** – Line, spline, rectangle and circle.
- **Extrude** – Turn rectangle and circle sketches into 3D mesh geometry.
- **Object Transformations** – Adjust position, rotation and scale.
- **Browser Panel** – Organize bodies and sketches.
- **Timeline** – View modeling operations.
- **Camera Controls** – Rotate, pan and zoom.
- **Project Files** – Save and load projects using `.kzd` files.
- **Light Interface** – Clean, minimal desktop workspace.

## Screenshots

*Screenshots coming soon.*

## Requirements

- Python 3.10+
- PySide6
- PyOpenGL
- PyOpenGL-accelerate (optional)

## Installation

Clone the repository:

```bash
git clone https://github.com/thebest-sc/KZ_DESIGN.git
```

Open the project folder:

```bash
cd KZ_DESIGN
```

Install dependencies:

```bash
py -m pip install PySide6 PyOpenGL
```

Run KZ Design:

```bash
py main.py
```

## Controls

| Action        | Control             |
| ------------- | ------------------- |
| Select object | Left mouse button   |
| Rotate camera | Right mouse + drag  |
| Pan camera    | Middle mouse + drag |
| Zoom          | Mouse wheel         |
| Sketch        | Left mouse clicks   |

## Current Limitations

KZ Design is still under active development.

- Geometry is currently rendered using triangle meshes.
- Extrude supports rectangle and circle sketches.
- Fillet and chamfer are not implemented yet.
- Boolean operations are not implemented yet.
- The timeline is currently a basic operation list, not a fully parametric history system.
- Selection is currently based on approximate object-center picking.

**Important:** KZ Design is currently an experimental mesh-based CAD application, not yet a full parametric CAD system.

## Roadmap

- [ ] OpenCASCADE integration
- [ ] True solid modeling (B-Rep)
- [ ] Parametric feature history
- [ ] Fillet and chamfer
- [ ] Boolean operations
- [ ] Improved sketch constraints
- [ ] Improved object selection
- [ ] STEP and STL import/export
- [ ] More advanced modeling tools

## Technology Stack

- Python
- PySide6
- PyOpenGL
- OpenGL
- JSON

## License

This project is currently experimental. A license has not yet been selected.

---

**KZ Design — Building a CAD alternative, one feature at a time.**

