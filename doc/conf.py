# If extensions (or modules to document with autodoc) are in another directory,
# add these directories to sys.path here. If the directory is relative to the
# documentation root, use os.path.abspath to make it absolute, like shown here.
from sys                 import modules, path as sys_path
from os                  import environ
from os.path             import abspath
from pathlib             import Path
from textwrap            import dedent

from sphinx.ext.napoleon import GoogleDocstring

# ==============================================================================
# Project configuration
# ==============================================================================
githubNamespace = "pyTooling"
githubProject = pythonProject = "pyTooling"
directoryName = pythonProject.replace('.', '/')


# ==============================================================================
# Project paths
# ==============================================================================
ROOT = Path(__file__).resolve().parent

sys_path.insert(0, abspath("."))
sys_path.insert(0, abspath(".."))
sys_path.insert(0, abspath(f"../{directoryName}"))

# pyTooling is a namespace package, so its '__path__' is fixed the first time it is imported. Importing it before the
# lines above would fix it to an installed copy and document that copy instead of this checkout.
from pyTooling.Packaging import extractVersionInformation


# ==============================================================================
# Project information and versioning
# ==============================================================================
# The version info for the project you're documenting, acts as replacement for
# |version| and |release|, also used in various other places throughout the
# built documents.
packageInformationFile = Path(f"../{directoryName}/Common/__init__.py")
versionInformation = extractVersionInformation(packageInformationFile)

project =   pythonProject
author =    versionInformation.Author
copyright = versionInformation.Copyright
version =   ".".join(versionInformation.Version.split(".")[:2])  # e.g. 2.3    The short X.Y version.
release =   versionInformation.Version


# ==============================================================================
# Miscellaneous settings
# ==============================================================================
# The master toctree document.
master_doc = "index"

# Add any paths that contain templates here, relative to this directory.
templates_path = ["_templates"]

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
# This pattern also affects html_static_path and html_extra_path.
exclude_patterns = [
	"_build",
	"_theme",
	"Thumbs.db",
	".DS_Store"
]

# The name of the Pygments (syntax highlighting) style to use.
pygments_style = "manni"


# ==============================================================================
# Restructured Text settings
# ==============================================================================
prologPath = Path("prolog.inc")
try:
	with prologPath.open("r", encoding="utf-8") as fileHandle:
		rst_prolog = fileHandle.read()
except Exception as ex:
	print(f"[ERROR:] While reading '{prologPath}'.")
	print(ex)
	rst_prolog = ""


# ==============================================================================
# Options for HTML output
# ==============================================================================
html_theme = "sphinx_rtd_theme"
html_theme_options = {
	"logo_only": True,
	"vcs_pageview_mode": 'blob',
	"navigation_depth": 5,
}
pyTooling_ReadTheDocsStyle = True

# GoatCounter counts the page views of the published documentation, which is built on GitHub Actions.
if environ.get("GITHUB_ACTIONS") == "true":
	html_js_files = [
		("https://gc.zgo.at/count.js", {"async": "async", "data-goatcounter": "https://pytooling.goatcounter.com/count"}),
	]

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ["_static"]

# Files served verbatim at the root of the published documentation, so a schema has a stable URL that doesn't move
# when the documentation's page structure does.
html_extra_path = ["_extra"]

# Every schema the package ships, found by extension rather than by importing the module that names them: reading
# 'LicenseOverrides.SCHEMA_FILES' would make building the documentation need the 'dependencies' extra at
# configuration time. They are served under 'Schemas/', the schema URL prefix, next to the pages describing them.
_resourceDirectory = ROOT / f"../{directoryName}/Resources"
_schemaDirectory =   ROOT / "_extra/Schemas"
_schemaDirectory.mkdir(parents=True, exist_ok=True)
for _schemaFile in (*_resourceDirectory.glob("*.json"), *_resourceDirectory.glob("*.xsd")):
	_schemaFile.copy(_schemaDirectory / _schemaFile.name)

html_logo = str(Path(html_static_path[0]) / "logo.png")
html_favicon = str(Path(html_static_path[0]) / "icon.png")

# Output file base name for HTML help builder.
htmlhelp_basename = f"{pythonProject}Doc"

# If not None, a 'Last updated on:' timestamp is inserted at every page
# bottom, using the given strftime format.
# The empty string is equivalent to '%b %d, %Y'.
html_last_updated_fmt = "%d.%m.%Y"

# ==============================================================================
# Python settings
# ==============================================================================
modindex_common_prefix = [
	f"{pythonProject}."
]

# ==============================================================================
# Options for LaTeX / PDF output
# ==============================================================================
latex_engine = "lualatex"
latex_use_xindy = False
latex_elements = {
	"papersize":   "a4paper",      # The paper size ('letterpaper' or 'a4paper').
	"pointsize":   "10pt",         # The font size ('10pt', '11pt' or '12pt').
	"inputenc":    "",             # Let LuaLaTeX handle input encoding
	"utf8extra":   "",
	"polyglossia": "",
	"babel":      r"\usepackage[english]{babel}",
	"fontenc":    r"\usepackage{fontspec}",  # Disable the default T1 font encoding (Essential for LuaLaTeX)
	"fontpkg":    dedent("""\
		\\usepackage[fontfamily=libertinus]{pytooling}
	"""),
	"passoptionstopackages": dedent("""\
		\\PassOptionsToPackage{verbatimvisiblespace=\\ }{sphinx}
	"""),
# "sphinxsetup": "verbatimvisiblespace=\\textvisiblespace"
# "figure_align": "htbp",     # Latex figure (float) alignment
	"makeindex":  r"\usepackage[columns=1]{idxlayout}\makeindex",
	"printindex": r"\def\twocolumn[#1]{#1}\printindex",
}

# Grouping the document tree into LaTeX files. List of tuples
# (source start file, target name, title,
#  author, documentclass [howto, manual, or own class]).
latex_documents = [
	( master_doc,
		f"{pythonProject}.tex",
		f"The {pythonProject} Documentation",
		 "Patrick Lehmann",
		 "manual"
	),
]


# ==============================================================================
# Extensions
# ==============================================================================
extensions = [
# Standard Sphinx extensions
	"sphinx.ext.autodoc",
	"sphinx.ext.extlinks",
	"sphinx.ext.intersphinx",
	"sphinx.ext.inheritance_diagram",
	"sphinx.ext.todo",
	"sphinx.ext.graphviz",
	"sphinx.ext.mathjax",
	"sphinx.ext.ifconfig",
	"sphinx.ext.viewcode",
# SphinxContrib extensions
#	"sphinxcontrib.mermaid",
# Other extensions
	"sphinx_design",
	"sphinx_autodoc_typehints",
	"autoapi.sphinx",
	"sphinx_toctree_level_up",
# pyTooling extensions
	"pyTooling.Sphinx",
]


# ==============================================================================
# Sphinx.Ext.InterSphinx
# ==============================================================================
intersphinx_mapping = {
	"python":       ("https://docs.python.org/3", None),
	"setup":        ("https://setuptools.pypa.io/en/latest", None),
	"requests":     ("https://requests.readthedocs.io/en/latest", None),
	"packaging":    ("https://packaging.pypa.io/en/stable", None),
	"matplotlib":   ("https://matplotlib.org/stable", None),
	"pyToolSphinx": ("https://pyTooling.github.io/pyTooling.Sphinx/", None),
	"pyToolGitHub": ("https://pyTooling.github.io/pyTooling.GitHub/", None),
	"pyToolGitLab": ("https://pyTooling.github.io/pyTooling.GitLab/", None),
}

# 'TestCase' is defined in 'unittest.case', so a base-class line names it that way, while Python's inventory knows only
# the public name 'unittest.TestCase'.
nitpick_ignore = [
	("py:class", "unittest.case.TestCase"),
]


# ==============================================================================
# Sphinx.Ext.AutoDoc
# ==============================================================================
# see: https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html#configuration
#autodoc_default_options = {
#	"private-members": True,
#	"special-members": True,
#	"inherited-members": True,
#	"exclude-members": "__weakref__"
#}
autodoc_class_signature = "separated"
autodoc_member_order = "bysource"       # alphabetical, groupwise, bysource
autodoc_typehints = "both"
#autoclass_content = "both"


# ==============================================================================
# Sphinx.Ext.ExtLinks
# ==============================================================================
extlinks = {
	"gh":      ("https://GitHub.com/%s", "gh:%s"),
	"pypi":    ("https://PyPI.org/project/%s", "%s"),
	"ghissue": (f"https://GitHub.com/{githubNamespace}/{githubProject}/issues/%s", "issue #%s"),
	"ghpull":  (f"https://GitHub.com/{githubNamespace}/{githubProject}/pull/%s", "pull request #%s"),
	"ghsrc":   (f"https://GitHub.com/{githubNamespace}/{githubProject}/blob/main/%s", None),
	"wiki":    ("https://en.wikipedia.org/wiki/%s", None),
}


# ==============================================================================
# Sphinx.Ext.Graphviz
# ==============================================================================
graphviz_output_format = "svg"


# ==============================================================================
# SphinxContrib.Mermaid
# ==============================================================================
#mermaid_cmd = "mmdc"
#mermaid_cmd_shell = "True"
#mermaid_params = [
#	'--backgroundColor', 'transparent',
#]
#mermaid_verbose = True


# ==============================================================================
# Sphinx.Ext.Inheritance_Diagram
# ==============================================================================
inheritance_node_attrs = {
#	"shape": "ellipse",
#	"fontsize": 14,
#	"height": 0.75,
	"color": "dodgerblue1",
	"style": "filled"
}


# ==============================================================================
# Sphinx.Ext.ToDo
# ==============================================================================
# If true, `todo` and `todoList` produce output, else they produce nothing.
todo_include_todos = True
todo_link_only = True


# ==============================================================================
# pyTooling.Sphinx
# ==============================================================================
# The entrypoints 'dependency-table' renders, by the identifier the documents name them with. A requirements file is
# read relative to this file; a package is read from the package index. The tables share one view of that index, so
# a package required by more than one entrypoint - and most of these overlap - is downloaded once per build.
pyTooling_Dependency_Requirements = {
	"package":       {"file":     "../requirements.txt"},
	"packaging":     {"package":  "pyTooling[packaging]"},
	"terminal":      {"package":  "pyTooling[terminal]"},
	"yaml":          {"package":  "pyTooling[yaml]"},
	"diagram":       {"package":  "pyTooling[diagram]"},
	"idna":          {"package":  "pyTooling[idna]"},
	"table":         {"package":  "pyTooling[table]"},
	"dependencies":  {"package":  "pyTooling[dependencies]"},
	"testing":       {"package":  "pyTooling[testing]"},
	"tracing":       {"package":  "pyTooling[tracing]"},
	"unittest":      {"file":     "../tests/unit/requirements.txt"},
	"benchmark":     {"file":     "../tests/benchmark/requirements.txt"},
	"performance":   {"file":     "../tests/performance/requirements.txt"},
	"documentation": {"file":     "requirements.txt"},
	"publishing":    {"file":     "../dist/requirements.txt"}
}


# ==============================================================================
# pyTooling.Sphinx - reports of domain 'report'
# ==============================================================================
pyTooling_Unittest_Testsuites = {
	"src": {
		"name":        f"{pythonProject}",
		"xml_report":  "../report/unit/unittest.xml",
		"pages":       "unittests/src",
	}
}
pyTooling_CodeCoverage_Packages = {
	"src": {
		"name":        f"{pythonProject}",
		"json_report": "../report/coverage/coverage.json",
		"sources":     "..",
		"pages":       "coverage/src",
		"fail_below":  80,
		"levels":      "default"
	}
}
pyTooling_DocCoverage_Packages = {
	"src": {
		"name":       f"{pythonProject}",
		"directory":  f"../{directoryName}",
		"pages":      "doccoverage/src",
		"fail_below": 80,
		"levels":     "default"
	}
}


# ==============================================================================
# Sphinx_Design
# ==============================================================================
# sd_fontawesome_latex = True


# ==============================================================================
# AutoAPI.Sphinx
# ==============================================================================
autoapi_modules = {
	f"{pythonProject}":  {
		"template": "package",
		"output":   pythonProject,
		"override": True
	}
}

for directory in [mod for mod in Path(f"../{directoryName}").iterdir() if mod.is_dir() and mod.name != "__pycache__"]:
	print(f"Adding module rule for '{pythonProject}.{directory.name}'")
	autoapi_modules[f"{pythonProject}.{directory.name}"] = {
		"template": "module",
		"output":   pythonProject,
		"override": True
	}


# ==============================================================================
# Sphinx.Ext.AutoDoc - deprecated aliases
# ==============================================================================
def skipDeprecatedAliases(app, what: str, name: str, obj, skip: bool, options) -> bool | None:
	"""
	Skip a lower-case property, if its class has the same property in CamelCase.

	The lower-case property is a deprecated alias, e.g. ``Point2D.x`` of ``Point2D.X``.

	:param app:     Sphinx application.
	:param what:    Type of the object the member belongs to.
	:param name:    Name of the member.
	:param obj:     The member.
	:param skip:    ``True``, if autodoc skips the member already.
	:param options: Options of the autodoc directive.
	:returns:       ``True`` to skip a deprecated alias, else ``None`` to keep autodoc's decision.
	"""
	if not isinstance(obj, property) or not name[:1].islower() or obj.fget is None:
		return None

	owner = modules.get(obj.fget.__module__)
	for part in obj.fget.__qualname__.split(".")[:-1]:
		owner = getattr(owner, part, None)

	if isinstance(getattr(owner, name[0].upper() + name[1:], None), property):
		return True

	return None


# ==============================================================================
# Sphinx.Ext.AutoDoc - doc-strings in Google style
# ==============================================================================
def convertGoogleDocStrings(app, what: str, name: str, obj, options, lines: list[str]) -> None:
	"""
	Convert a doc-string inherited from :mod:`unittest`, which is written in Google style, to ReStructuredText.

	The extension ``sphinx.ext.napoleon`` converts every doc-string: the beginning of an own one with a colon would be
	taken as a type.

	:param app:     Sphinx application.
	:param what:    Type of the documented object.
	:param name:    Full name of the documented object.
	:param obj:     The documented object.
	:param options: Options of the autodoc directive.
	:param lines:   Lines of the doc-string, which are replaced.
	"""
	if (getattr(obj, "__module__", None) or "").split(".")[0] == "unittest":
		lines[:] = GoogleDocstring(lines, what=what, name=name, obj=obj).lines()


def setup(app) -> None:
	app.connect("autodoc-skip-member", skipDeprecatedAliases)
	app.connect("autodoc-process-docstring", convertGoogleDocStrings)

	# Installed beside this checkout, pyTooling.Sphinx is a portion of the namespace package pyTooling, and AutoAPI would
	# document it as a subpackage. Its extension is loaded by now, so the namespace is narrowed to this checkout.
	import pyTooling

	pyTooling.__path__ = [str((ROOT.parent / directoryName).resolve())]

	# pytest imports 'Session' for type checkers only. Without it, the annotations of the constructor inherited by
	# MarkedUnitTestCase can't be resolved, and 'Path' is taken for one of pyTooling's classes of this name.
	from _pytest      import nodes
	from _pytest.main import Session

	nodes.Session = Session
