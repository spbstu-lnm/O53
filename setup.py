from pathlib import Path
import pybind11
from setuptools import Extension, setup

ROOT = Path(__file__).parent
extension = Extension(
    "mystring",
    sources=[
        str(ROOT / "native" / "MyString.cpp"),
        str(ROOT / "native" / "MyString_wrapper.cpp"),
    ],
    include_dirs=[pybind11.get_include(), str(ROOT / "native")],
    language="c++",
    extra_compile_args=["-std=c++17", "-O2"],
)
setup(
    name="myvim-o53",
    version="0.1.0",
    package_dir={"": "src"},
    packages=["myvim"],
    ext_modules=[extension],
)
