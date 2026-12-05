from pathlib import Path

import pybind11
from setuptools import Extension, setup


ROOT = Path(__file__).resolve().parent
NATIVE_DIR = ROOT / "native"

extension = Extension(
    "mystring",
    sources=[
        (NATIVE_DIR / "MyString.cpp").relative_to(ROOT).as_posix(),
        (NATIVE_DIR / "MyString_wrapper.cpp").relative_to(ROOT).as_posix(),
    ],
    include_dirs=[
        pybind11.get_include(),
        NATIVE_DIR.relative_to(ROOT).as_posix(),
    ],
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
