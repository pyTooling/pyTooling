# ==================================================================================================================== #
#             _____           _ _              _   _ ____  ___                                                         #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _ | | | |  _ \|_ _|                                                        #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || | | | |_) || |                                                         #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |_| |  _ < | |                                                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)___/|_| \_\___|                                                        #
# |_|    |___/                          |___/                                                                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""
This package provides representations of Uniform Resource Identifiers (URI): the generic URI, the Uniform Resource
Locator (URL) and the Uniform Resource Name (URN, :rfc:`8141`).

.. code-block::

   scheme://[user[:password]@]domain.tld[:port][/path/to/file][?query][#fragment]

The syntax is the one of :rfc:`3986` (an absolute URI with an authority); ``file`` URLs follow :rfc:`8089`. An IRI
(:rfc:`3987`), which may hold Unicode characters, is read with ``URL.Parse(..., iri=True)``.
"""
from __future__            import annotations

from enum                  import Flag
from re                    import DOTALL, compile as re_compile
from string                import ascii_lowercase, ascii_uppercase, punctuation
from unicodedata           import category as unicodeCategory
from urllib.parse          import quote as urlQuote, unquote as urlUnquote
from typing                import ClassVar, Iterable, Optional as Nullable, Union

from pyTooling.Decorators  import export, readonly
from pyTooling.Exceptions  import MissingDependencyError, ToolingException
from pyTooling.Common      import getFullyQualifiedName
from pyTooling.MetaClasses import ExtendedType, abstractmethod
from pyTooling.GenericPath import RootMixin, ElementMixin, PathMixin


__all__ = [
	"URI_PATTERN", "URI_REGEXP", "URN_PATTERN", "URN_REGEXP", "URL_PATTERN", "URL_REGEXP", "SCP_ADDRESS_PATTERN",
	"SCP_ADDRESS_REGEXP", "DOI_RESOLVER"
]

URL_PATTERN = (
	r"""(?P<scheme>[a-zA-Z][-a-zA-Z0-9+.]*)://"""
	r"""(?:(?P<user>(?:[-a-zA-Z0-9._~!$&'()*+,;=]|%[0-9A-Fa-f]{2})+)"""
	r"""(?::(?P<password>(?:[-a-zA-Z0-9._~!$&'()*+,;=:]|%[0-9A-Fa-f]{2})+))?@)?"""
	r"""(?P<host>\[[0-9A-Fa-f:.]+\]|(?:[-a-zA-Z0-9_]+)(?:\.[-a-zA-Z0-9_]+)*\.?)?"""
	r"""(?:\:(?P<port>\d+))?"""
	r"""(?P<path>(?:/[^?#]*)?)"""
	r"""(?:\?(?P<query>[^#]*?))?"""
	r"""(?:#(?P<fragment>.*?))?"""
)
"""Regular expression pattern for validating and splitting a URL."""

URL_REGEXP = re_compile("^" + URL_PATTERN + r"\Z")
"""Precompiled regular expression for URL validation."""

URI_PATTERN = (
	r"""(?P<scheme>[a-zA-Z][-a-zA-Z0-9+.]*):"""
	r"""(?P<schemeSpecificPart>[^?#]*)"""
	r"""(?:\?(?P<query>[^#]*))?"""
	r"""(?:#(?P<fragment>.*))?"""
)
"""Regular expression pattern for validating and splitting a URI: scheme, scheme-specific part, query and fragment."""

URI_REGEXP = re_compile("^" + URI_PATTERN + r"\Z")
"""Precompiled regular expression for URI validation."""

_PCHAR = r"""(?:[-a-zA-Z0-9._~!$&'()*+,;=:@]|%[0-9A-Fa-f]{2})"""
"""Regular expression pattern of one path character of :rfc:`3986` (``pchar``)."""

URN_PATTERN = (
	r"""(?P<scheme>[uU][rR][nN]):"""
	r"""(?P<namespaceID>[a-zA-Z0-9][-a-zA-Z0-9]{0,30}[a-zA-Z0-9]):"""
	r"""(?P<namespaceSpecificString>""" + _PCHAR + r"""(?:""" + _PCHAR + r"""|/)*)"""
	r"""(?:\?\+(?P<resolution>""" + _PCHAR + r"""(?:(?!\?=)(?:""" + _PCHAR + r"""|[/?]))*))?"""
	r"""(?:\?=(?P<query>""" + _PCHAR + r"""(?:""" + _PCHAR + r"""|[/?])*))?"""
	r"""(?:#(?P<fragment>(?:""" + _PCHAR + r"""|[/?])*))?"""
)
"""Regular expression pattern for validating and splitting a URN (:rfc:`8141`)."""

URN_REGEXP = re_compile("^" + URN_PATTERN + r"\Z")
"""Precompiled regular expression for URN validation."""

_NAMESPACE_ID = re_compile(r"[a-zA-Z0-9][-a-zA-Z0-9]{0,30}[a-zA-Z0-9]")
"""Precompiled regular expression for a URN's namespace identifier (:rfc:`8141`, section 2)."""

SCP_ADDRESS_PATTERN = (
	r"""(?:(?P<user>[^@/:\[\]]+)@)?"""
	r"""(?P<host>\[[0-9A-Fa-f:.]+\]|(?:[-a-zA-Z0-9_]+)(?:\.[-a-zA-Z0-9_]+)*\.?)"""
	r""":(?P<path>[^\x00-\x1f\x7f]*)"""
)
"""Regular expression pattern for validating and splitting an SCP-like address ``[user@]host:[path]``."""

SCP_ADDRESS_REGEXP = re_compile("^" + SCP_ADDRESS_PATTERN + r"\Z")
"""Precompiled regular expression for SCP-like address validation."""

_SCHEME_PREFIX = re_compile(r"[a-zA-Z][-a-zA-Z0-9+.]*://")
"""Precompiled regular expression for the leading scheme."""

_SCHEME = re_compile(r"[a-zA-Z][-a-zA-Z0-9+.]*")
"""Precompiled regular expression for a scheme name (:rfc:`3986`, section 3.1)."""

_IRI_HOST = re_compile(
	r"""(?P<prefix>[a-zA-Z][-a-zA-Z0-9+.]*://(?:[^/?#@]*@)?)"""
	r"""(?P<host>[^/?#:@\[\]]*)"""
	r"""(?P<rest>.*)"""
)
"""Precompiled regular expression splitting an IRI into scheme and user information, host, and the rest."""

_PORT = re_compile(
	r"""(?P<prefix>(?P<scheme>[a-zA-Z][-a-zA-Z0-9+.]*)://(?:[^/?#@]*@)?(?P<host>\[[^\]/?#]*\]|[^/?#:@\[\]]*))"""
	r""":(?P<port>[^/?#]*)"""
)
"""Precompiled regular expression for the text after the host's ``:``, where a URL has its port."""

_USER_INFORMATION = re_compile(r"""[^/?#]*://(?P<userInformation>[^/?#]*)@""")
"""Precompiled regular expression for everything between a URL's ``://`` and the last ``@`` of its authority."""

_AUTHORITY_START = (
	r"""(?!(?i:(?:file://(?:[a-z]:)?|unix://)/|urn:|doi:))"""
	r"""(?:(?:[^:/?#@]*:?/)?/+|(?i:mailto|sips?):)?+(?:[^:/?#@]*//+)?+"""
)
"""Regular expression pattern for everything before the user name in a text, which might be no valid URL."""

_USERNAME = re_compile(_AUTHORITY_START + r"""(?P<username>[^/?#]+)(?=@)""")
"""Precompiled regular expression for the user name in a text without a password, which might be no valid URL."""

_PASSWORD = re_compile(
	_AUTHORITY_START +
	r"""(?!\[[0-9A-Fa-f:.]+\])(?P<username>[^:/?#]*):"""
	r"""(?P<password>.+(?=@)|[^/?#]+(?=%40))""",
	DOTALL
)
"""Precompiled regular expression for the password in a text, which might be no valid URL: everything between the first
``:`` of the authority and the last ``@`` of the text, as an unencoded password can hold each delimiter of a URL. A URN,
a DOI name, and a ``file`` or ``unix`` URL without a host have no password."""


DOI_RESOLVER = "https://doi.org/"
"""URL of the DOI resolver; a percent-encoded DOI name appended to it is the DOI name's HTTP proxy form."""

_DOI_PREFIX = re_compile(r"(?P<directoryIndicator>[0-9]+)\.(?P<registrantCode>[0-9]+(?:\.[0-9]+)*)")
"""Precompiled regular expression for a DOI prefix: a directory indicator and a registrant code, digits separated by
``.``."""

_DOI_DIRECTORY_INDICATOR = re_compile(r"[0-9]+")
"""Precompiled regular expression for a DOI's directory indicator: digits."""

_DOI_REGISTRANT_CODE = re_compile(r"[0-9]+(?:\.[0-9]+)*")
"""Precompiled regular expression for a DOI's registrant code: digits, optionally further ``.``-separated digits."""

_DOI_SAFE = "-._~!$&'()*+;=:@"
"""Characters, besides letters and digits, a DOI name keeps in its percent-encoded form (DOI Handbook)."""

_DOI_FORMS = ("doi:", "urn:doi:", "https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/")
"""Leading strings of a DOI name's URI, URN and HTTP proxy forms, in lower case."""

_ASCII_LOWER = str.maketrans(ascii_uppercase, ascii_lowercase)
"""Translation of the letters ``A`` to ``Z`` to lower case, leaving every other character as it is."""


FORBIDDEN_CHARACTERS = " <>\"{}|\\^`"
"""Characters :rfc:`3986` forbids in a URL unless they are percent-encoded."""


def _hidePassword(text: str, start: int = 0, end: Nullable[int] = None, hideUsername: bool = False) -> str:
	"""
	Return a text or a part of it with the password replaced by ``***``, so it can be quoted in a message.

	The text needn't be a valid URL. If it's ambiguous where the password ends, more than the password is replaced.

	:param text:         The complete text, e.g. a URL which can't be parsed.
	:param start:        Optional, index of the part's first character. Default: ``0``.
	:param end:          Optional, index after the part's last character. Default: ``None``, the end of the text.
	:param hideUsername: Optional, if ``True``, user name and password are replaced by one ``***``. Default: ``False``.
	:returns:            The part of the text without the password.
	"""
	if end is None:
		end = len(text)

	if (match := _PASSWORD.match(text)) is not None:
		last =  match.end("password")
		first = match.start("username" if hideUsername else "password")
	elif hideUsername and (match := _USERNAME.match(text)) is not None:
		first, last = match.span("username")
	else:
		return text[start:end]

	if last <= start or end <= first:
		return text[start:end]

	return f"{text[start:max(start, first)]}***{text[min(last, end):end]}"


@export
class URLError(ToolingException):
	"""
	Raised when a URL can't be parsed, or a hostname's A-label can't be decoded.

	The message and the notes quote the text, which can't be parsed. A password in it is replaced by ``***``.

	.. note::

	   :class:`urllib.error.URLError` from the standard library carries the same name and a different meaning - it
	   reports that a *request* failed. A module using both imports one of them under another name.
	"""


@export
class Protocols(Flag):
	"""
	Enumeration of supported URL schemes.

	The members are flags, so a scheme secured by a transport is the combination of that transport and the plain
	protocol: :attr:`HTTPS` is :attr:`TLS` with :attr:`HTTP`, and :attr:`SFTP` is :attr:`SSH` carrying its own file
	transfer. A scheme can therefore be asked which transport secures it, without enumerating every variant:

	.. code-block:: Python

	   if Protocols.TLS in url.Scheme:
	     print(f"'{url}' is secured by TLS.")

	   if url.Scheme.IsEncrypted:
	     print(f"'{url}' is encrypted.")

	.. attention::

	   :attr:`TLS` answers *"is this TLS"*, not *"is this encrypted"* - :attr:`SSH` and :attr:`SFTP` are encrypted
	   and carry no :attr:`TLS` flag. Use :attr:`IsEncrypted`, which asks for both.

	   :attr:`SFTP` is **not** :attr:`FTP` carried by :attr:`SSH`: it is a protocol of its own, defined as an SSH
	   subsystem and sharing nothing with FTP but its purpose. :attr:`FTP` secured by :attr:`TLS` is :attr:`FTPS`.

	.. note::

	   :attr:`TCP` and :attr:`UDP` name a scheme written as ``tcp://host:port``, which is what ZeroMQ, the Docker
	   daemon and syslog configurations use. They do **not** combine with the other members the way :attr:`TLS` and
	   :attr:`SSH` do: ``http://`` runs over TCP without saying so, so :attr:`HTTP` carries no :attr:`TCP` flag.
	   ``tcp`` is not registered with IANA - ``udp`` is registered provisionally - but both appear often enough that
	   refusing them would be unhelpful.

	.. caution::

	   The enumeration lists the schemes written as ``scheme://``, and :meth:`URL.Parse` raises
	   :exc:`URLError` for one it doesn't know - so a scheme missing here makes a URL unparseable. Schemes are added
	   as they are needed.

	   An **opaque** scheme - ``mailto:a@b.org``, ``urn:isbn:…``, and ``sip:alice@atlanta.com``, whose URI carries no
	   ``//`` - is a different matter: :data:`URL_PATTERN` only recognises a scheme before ``://``, so
	   :meth:`URL.Parse` rejects such a URI for its missing scheme. Listing it here would change nothing.
	"""

	TLS      = 1      #: Transport Layer Security
	FILE     = 2      #: Local files
	HTTP     = 4      #: Hyper Text Transfer Protocol
	FTP      = 8      #: File Transfer Protocol
	WS       = 16     #: WebSocket
	SSH      = 32     #: Secure Shell
	GIT      = 64     #: Git's own transport
	LDAP     = 128    #: Lightweight Directory Access Protocol
	TCP      = 512    #: A raw TCP endpoint, the higher protocol unspecified - as ZeroMQ and Docker write it.
	UDP      = 1024   #: A raw UDP endpoint of an unspecified higher protocol.
	UNIX     = 2048   #: A local Unix domain socket, addressed by a file system path.
	MQTT     = 4096   #: Message Queuing Telemetry Transport
	AMQP     = 8192   #: Advanced Message Queuing Protocol - the protocol RabbitMQ speaks.
	REDIS    = 16384  #: Redis
	MONGODB  = 32768  #: MongoDB
	POSTGRES = 65536  #: PostgreSQL

	HTTPS  = TLS | HTTP   #: SSL/TLS secured HTTP: combination of :attr:`TLS` and :attr:`HTTP`.
	FTPS   = TLS | FTP    #: SSL/TLS secured FTP: combination of :attr:`TLS` and :attr:`FTP`.
	WSS    = TLS | WS     #: SSL/TLS secured WebSocket: combination of :attr:`TLS` and :attr:`WS`.
	LDAPS  = TLS | LDAP   #: SSL/TLS secured LDAP: combination of :attr:`TLS` and :attr:`LDAP`.
	SFTP   = SSH | 256    #: SSH File Transfer Protocol, carried by :attr:`SSH`.
	MQTTS  = TLS | MQTT   #: SSL/TLS secured MQTT: combination of :attr:`TLS` and :attr:`MQTT`.
	AMQPS  = TLS | AMQP   #: SSL/TLS secured AMQP: combination of :attr:`TLS` and :attr:`AMQP`.
	REDISS = TLS | REDIS  #: SSL/TLS secured Redis: combination of :attr:`TLS` and :attr:`REDIS`.

	POSTGRESQL = POSTGRES  #: Alias of :attr:`POSTGRES`, the spelling ``libpq`` documents.

	@readonly
	def IsEncrypted(self) -> bool:
		"""
		Read-only property to return whether the scheme is encrypted.

		A scheme is encrypted when it is secured by :attr:`TLS` or carried by :attr:`SSH`, so this answers e.g.
		for :attr:`HTTPS` or :attr:`SFTP` alike - which testing a single flag doesn't.

		:returns: ``True``, if the scheme is secured by TLS or carried by SSH.
		"""
		return bool(self & (Protocols.TLS | Protocols.SSH))


@export
class Host(RootMixin):
	"""Represents a host as either hostname, DNS or IP-address including the port number in a URL."""

	_hostname: str            #: Name of the host (DNS name or IP address).
	_port:     Nullable[int]  #: Optional port number.

	def __init__(
		self,
		hostname: str,
		port:     Nullable[int] = None
	) -> None:
		"""
		Initialize a host instance described by host name and port number.

		:param hostname:    Name of the host (either IP address or DNS).
		:param port:        Optional, port number.
		:raises ValueError: If parameter 'hostname' is None or empty.
		:raises TypeError:  If parameter 'hostname' is not of type :class:`str`.
		:raises TypeError:  If parameter 'port' is not of type :class:`int`.
		:raises ValueError: If parameter 'port' is out of range 0..65535.
		"""
		super().__init__()

		if hostname is None:
			raise ValueError("Parameter 'hostname' is None.")
		elif not isinstance(hostname, str):
			ex = TypeError("Parameter 'hostname' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(hostname)}'.")
			raise ex
		elif hostname == "":
			raise ValueError("Parameter 'hostname' is empty.")

		self._hostname = hostname

		if port is None:
			pass
		elif not isinstance(port, int):
			ex = TypeError("Parameter 'port' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(port)}'.")
			raise ex
		elif not (0 <= port < 65536):
			ex = ValueError("Parameter 'port' is out of range 0..65535.")
			ex.add_note(f"Got value '{port}'.")
			raise ex

		self._port = port

	@readonly
	def Hostname(self) -> str:
		"""
		Read-only property to access the hostname.

		:returns: Hostname as DNS name or IP address.
		"""
		return self._hostname

	@readonly
	def UnicodeHostname(self) -> str:
		"""
		Read-only property to return the hostname with its A-labels decoded to Unicode.

		A URL carries an internationalized domain name (IDN) as A-labels, the ASCII form of IDNA 2008 (:rfc:`5890`), and
		this property returns the Unicode form a user reads: ``www.xn--mller-kva.de`` |rarr| ``www.müller.de``. A label
		that is no A-label - an ASCII label, an IP address - is returned unchanged. Only decoding an A-label needs the
		``idna`` package.

		:returns:                       Hostname with its A-labels decoded to Unicode.
		:raises MissingDependencyError: If the hostname holds an A-label and the ``idna`` extra isn't installed.
		:raises URLError:               If a label starts with ``xn--`` and is no A-label of IDNA 2008. |br|
		                                The note gives the reason of the ``idna`` package.
		"""
		if "xn--" not in self._hostname.lower():
			return self._hostname

		try:
			from idna import IDNAError, decode as idnaDecode
		except ImportError as ex:
			raise MissingDependencyError(dependency="idna", extra="idna") from ex

		labels = []
		for label in self._hostname.split("."):
			if label[:4].lower() == "xn--":
				try:
					labels.append(idnaDecode(label))
				except IDNAError as cause:
					ex = URLError(f"Label {label!r} of hostname {self._hostname!r} is no A-label of IDNA 2008.")
					ex.add_note(f"IDNA: {cause}")
					raise ex from cause
			else:
				labels.append(label)

		return ".".join(labels)

	@readonly
	def Port(self) -> Nullable[int]:
		"""
		Read-only property to access the optional port number.

		:returns: Optional port number.
		"""
		return self._port

	def __str__(self) -> str:
		"""
		Return a string representation of this host.

		:returns: Hostname, followed by ``:port`` if a port is specified.
		"""
		result = self._hostname
		if self._port is not None:
			result += f":{self._port}"

		return result

	def Copy(self) -> Host:
		"""
		Create a copy of this object.

		:returns: A new :class:`Host` instance.
		"""
		return self.__class__(
			self._hostname,
			self._port
		)


@export
class Element(ElementMixin):
	"""Derived class for the URL context."""


@export
class Path(PathMixin):
	"""Represents a path in a URL."""

	ELEMENT_DELIMITER: ClassVar[str] = "/"                #: Delimiter symbol in URLs between path elements.
	ROOT_DELIMITER:    ClassVar[str] = "/"                #: Delimiter symbol in URLs between root and first element.
	ELEMENT_TYPE:      ClassVar[type[Element]] = Element  #: Type an element of a URL's path has.


@export
class QueryParameter(metaclass=ExtendedType, slots=True):
	"""
	Base-class of a parameter in a URL's query: a key with one value or with a sequence of values.

	:rfc:`3986` puts no structure into a query. The common form are ``key=value`` pairs separated by ``&``, in which a
	key may repeat - a form with a multi-select or a group of checkboxes sends ``tag=a&tag=b``. A key written once is a
	:class:`KeyValuePair`, a key written several times a :class:`KeySequencePair`. Both answer :attr:`Value` and
	:attr:`Values`, so a reader needn't know which one it got.
	"""

	_key: str  #: The parameter's name.

	def __init__(self, key: str) -> None:
		"""
		Initializes a query parameter by its key.

		:param key:         The parameter's name.
		:raises ValueError: If parameter 'key' is ``None``.
		:raises TypeError:  If parameter 'key' is not of type :class:`str`.
		"""
		if key is None:
			raise ValueError("Parameter 'key' is None.")
		elif not isinstance(key, str):
			ex = TypeError("Parameter 'key' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(key)}'.")
			raise ex

		self._key = key

	@readonly
	def Key(self) -> str:
		"""
		Read-only property to access the parameter's name (:attr:`_key`).

		:returns: The parameter's name.
		"""
		return self._key

	@readonly
	@abstractmethod
	def Value(self) -> Nullable[str]:  # type: ignore[empty-body]
		"""
		Read-only property to return the parameter's value.

		A parameter written without ``=`` (``?verbose``) has the value ``None``, one with an empty value (``?verbose=``)
		the value ``""``. A key written several times answers its last value, as a dictionary of the pairs would.

		:returns: The parameter's (last) value.
		"""

	@readonly
	@abstractmethod
	def Values(self) -> tuple[Nullable[str], ...]:  # type: ignore[empty-body]
		"""
		Read-only property to return all values of the parameter, in the order they were written.

		:returns: A tuple containing the parameter's values; one value for a key written once.
		"""

	@abstractmethod
	def __str__(self) -> str:  # type: ignore[empty-body]
		"""
		Return the parameter as it is written in a query.

		:returns: ``key=value`` per value, joined by ``&``; ``key`` alone for the value ``None``.
		"""


@export
class KeyValuePair(QueryParameter):
	"""A parameter of a URL's query whose key is written once: ``?key=value``."""

	_value: Nullable[str]  #: The parameter's value; ``None`` for a parameter without ``=``.

	def __init__(self, key: str, value: Nullable[str]) -> None:
		"""
		Initializes a query parameter with one value.

		:param key:         The parameter's name.
		:param value:       The parameter's value. ``None`` is a parameter without ``=``.
		:raises ValueError: If parameter 'key' is ``None``.
		:raises TypeError:  If parameter 'key' is not of type :class:`str`.
		:raises TypeError:  If parameter 'value' is not of type :class:`str`.
		"""
		super().__init__(key)

		if value is not None and not isinstance(value, str):
			ex = TypeError("Parameter 'value' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex

		self._value = value

	@readonly
	def Value(self) -> Nullable[str]:
		"""
		Read-only property to access the parameter's value (:attr:`_value`).

		A parameter written without ``=`` (``?verbose``) has the value ``None``, one with an empty value (``?verbose=``)
		the value ``""``.

		:returns: The parameter's value.
		"""
		return self._value

	@readonly
	def Values(self) -> tuple[Nullable[str], ...]:
		"""
		Read-only property to return the parameter's value as a sequence of values.

		:returns: A 1-tuple consisting of the parameter's value, or ``None`` for a parameter without ``=``.
		"""
		return (self._value, )

	def __str__(self) -> str:
		"""
		Return the parameter as it is written in a query.

		:returns: ``key=value``, or ``key`` alone for the value ``None``.
		"""
		return self._key if self._value is None else f"{self._key}={self._value}"


@export
class KeySequencePair(QueryParameter):
	"""A parameter of a URL's query whose key is written several times: ``?key=value1&key=value2``."""

	_values: tuple[Nullable[str], ...]  #: The parameter's values, in the order they were written.

	def __init__(self, key: str, values: Iterable[Nullable[str]]) -> None:
		"""
		Initializes a query parameter with a sequence of values.

		:param key:         The parameter's name.
		:param values:      The parameter's values, in the order they are written. ``None`` is a value without ``=``.
		:raises ValueError: If parameter 'key' is ``None``.
		:raises TypeError:  If parameter 'key' is not of type :class:`str`.
		:raises ValueError: If parameter 'values' is ``None``.
		:raises TypeError:  If parameter 'values' is not iterable.
		:raises TypeError:  If an element of parameter 'values' is not of type :class:`str`.
		:raises ValueError: If parameter 'values' is empty.
		"""
		super().__init__(key)

		if values is None:
			raise ValueError("Parameter 'values' is None.")
		elif not isinstance(values, Iterable):
			ex = TypeError("Parameter 'values' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(values)}'.")
			raise ex

		valueTuple = tuple(values)
		for value in valueTuple:
			if value is not None and not isinstance(value, str):
				ex = TypeError("Element of parameter 'values' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
				raise ex

		if len(valueTuple) == 0:
			raise ValueError("Parameter 'values' is empty.")

		self._values = valueTuple

	@readonly
	def Value(self) -> Nullable[str]:
		"""
		Read-only property to return the parameter's last value.

		That is what a dictionary of the pairs would keep, so code reading one value per key gets the same result as
		before the key was written twice. All values are in :attr:`Values`.

		:returns: The parameter's last value.
		"""
		return self._values[-1]

	@readonly
	def Values(self) -> tuple[Nullable[str], ...]:
		"""
		Read-only property to access the parameter's values (:attr:`_values`).

		:returns: A tuple containing the parameter's values, in the order they were written.
		"""
		return self._values

	def __str__(self) -> str:
		"""
		Return the parameter as it is written in a query.

		:returns: ``key=value`` per value, joined by ``&``; ``key`` alone for the value ``None``.
		"""
		return "&".join(self._key if value is None else f"{self._key}={value}" for value in self._values)


@export
class URI(metaclass=ExtendedType, slots=True):
	"""
	Represents a URI (Uniform Resource Identifier): a scheme, a scheme-specific part, a query and a fragment.

	.. code-block::

	   scheme:scheme-specific-part[?query][#fragment]

	This is the generic syntax of :rfc:`3986`, which accepts every scheme, also those naming no host: ``mailto:``,
	``tel:``, ``urn:``. A URI with an authority (``//host``) and a scheme of :class:`Protocols` is a :class:`URL`, which
	derives from this class and splits the scheme-specific part into user, password, host and path.
	:meth:`Parse` returns a :class:`URL` for such a URI.
	"""

	_scheme:             Union[str, Protocols]                #: Scheme in lower case; a URL's Protocols member.
	_schemeSpecificPart: Nullable[str]                        #: Scheme-specific part; ``None`` in a URL.
	_query:              Nullable[dict[str, QueryParameter]]  #: Query parameters by name; ``None`` without query.
	_fragment:           Nullable[str]                        #: Fragment; ``None`` if the URI has none.

	def __init__(
		self,
		scheme:             Union[str, Protocols],
		schemeSpecificPart: Nullable[str],
		query:              Nullable[Iterable[QueryParameter]] = None,
		fragment:           Nullable[str] = None
	) -> None:
		"""
		Initializes a Uniform Resource Identifier (URI).

		:param scheme:             The scheme's name, e.g. ``mailto``; a :class:`URL` passes its :class:`Protocols` member.
		:param schemeSpecificPart: The part between the scheme's ``:`` and the query, e.g. ``user@example.org``.
		                           ``None`` is passed by a :class:`URL`, which computes it from its parts.
		:param query:              Optional, the query's parameters. An empty iterable is an empty query (``?``).
		:param fragment:           Optional, fragment.
		:raises ValueError:        If parameter 'scheme' is ``None``.
		:raises TypeError:         If parameter 'scheme' is not of type :class:`str`.
		:raises ValueError:        If parameter 'scheme' is no scheme name of :rfc:`3986`.
		:raises TypeError:         If parameter 'schemeSpecificPart' is not of type :class:`str`.
		:raises TypeError:         If parameter 'query' is not iterable.
		:raises TypeError:         If an element of parameter 'query' is not of type :class:`QueryParameter`.
		:raises ValueError:        If parameter 'query' holds a key twice. |br|
		                           A key with several values is a :class:`KeySequencePair`.
		:raises TypeError:         If parameter 'fragment' is not of type :class:`str`.
		"""
		if scheme is None:
			raise ValueError("Parameter 'scheme' is None.")
		elif isinstance(scheme, Protocols):
			self._scheme = scheme
		elif not isinstance(scheme, str):
			ex = TypeError("Parameter 'scheme' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(scheme)}'.")
			raise ex
		elif _SCHEME.fullmatch(scheme) is None:
			ex = ValueError("Parameter 'scheme' is no scheme name.")
			ex.add_note(f"Got value '{scheme}'. A scheme starts with a letter, followed by letters, digits, '+', '-' or '.'.")
			raise ex
		else:
			self._scheme = scheme.lower()

		if schemeSpecificPart is not None and not isinstance(schemeSpecificPart, str):
			ex = TypeError("Parameter 'schemeSpecificPart' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(schemeSpecificPart)}'.")
			raise ex

		self._schemeSpecificPart = schemeSpecificPart

		if query is not None:
			if not isinstance(query, Iterable):
				ex = TypeError("Parameter 'query' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(query)}'.")
				raise ex

			self._query = parameters = {}
			for parameter in query:
				if not isinstance(parameter, QueryParameter):
					ex = TypeError("Element of parameter 'query' is not of type 'QueryParameter'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(parameter)}'.")
					raise ex
				elif parameter._key in parameters:
					ex = ValueError(f"Parameter 'query' has key '{parameter._key}' twice.")
					ex.add_note("A key with several values is a 'KeySequencePair'.")
					raise ex

				parameters[parameter._key] = parameter
		else:
			self._query = None

		if fragment is not None and not isinstance(fragment, str):
			ex = TypeError("Parameter 'fragment' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fragment)}'.")
			raise ex

		self._fragment = fragment

	@readonly
	def Scheme(self) -> str:
		"""
		Read-only property to access the scheme (:attr:`_scheme`).

		:returns: The scheme's name in lower case, e.g. ``mailto``.
		"""
		return self._scheme  # type: ignore[return-value]

	@readonly
	def SchemeSpecificPart(self) -> str:
		"""
		Read-only property to access the scheme-specific part (:attr:`_schemeSpecificPart`).

		:returns: The part between the scheme's ``:`` and the query, e.g. ``user@example.org`` in
		          ``mailto:user@example.org``.
		"""
		return self._schemeSpecificPart  # type: ignore[return-value]

	@readonly
	def Query(self) -> Nullable[dict[str, QueryParameter]]:
		"""
		Read-only property to access the query's parameters by key (:attr:`_query`).

		A key written once is a :class:`KeyValuePair`, a key written several times (``?tag=a&tag=b``) a
		:class:`KeySequencePair`; both answer :attr:`~QueryParameter.Value` and :attr:`~QueryParameter.Values`. A
		parameter written without ``=`` (``?verbose``) has the value ``None``, one with an empty value (``?verbose=``)
		the value ``""``. A URL with an empty query (``https://example.org/?``) has an empty dictionary, a URL without
		a query ``None``.

		:returns: The query's parameters by key.
		"""
		return self._query

	@readonly
	def Fragment(self) -> Nullable[str]:
		"""
		Read-only property to access the fragment (:attr:`_fragment`).

		:returns: The fragment, ``None`` if the URI has none.
		"""
		return self._fragment

	@classmethod
	def Parse(cls, uri: str) -> URI:
		"""
		Parse a URI string and return the URI object - a :class:`URL`, if the URI is one.

		A URI is read by the generic syntax of :rfc:`3986` (:data:`URI_PATTERN`): a scheme, ``:``, the scheme-specific
		part, an optional query and an optional fragment. Every scheme is accepted. If the scheme-specific part starts
		with ``//`` (an authority) and the scheme is one of :class:`Protocols`, the URI is a URL and is read by
		:meth:`URL.Parse`, with that method's checks; ``URI.Parse("https://example.org/")`` returns a :class:`URL`,
		``URI.Parse("mailto:user@example.org")`` a :class:`URI`. A URI of the scheme ``urn`` is read by
		:meth:`URN.Parse` and returned as a :class:`URN`.

		:param uri:         The URI.
		:returns:           The URI object, a :class:`URL` for a URL, a :class:`URN` for a URN.
		:raises ValueError: If parameter 'uri' is ``None``.
		:raises TypeError:  If parameter 'uri' is not of type :class:`str`.
		:raises URLError:   When the URI holds a character :rfc:`3986` forbids, which is not allowed in a URI. |br|
		                    The note names the character and how to write it percent-encoded.
		                    If the password holds the character, the note doesn't name it.
		:raises URLError:   When the URI holds a non-ASCII character.
		:raises URLError:   When the URI doesn't start with a scheme followed by ``:``.
		:raises URLError:   When a URL or a URN doesn't follow its syntax, as :meth:`URL.Parse` and :meth:`URN.Parse`
		                    report it.
		"""
		if uri is None:
			raise ValueError("Parameter 'uri' is None.")
		elif not isinstance(uri, str):
			ex = TypeError("Parameter 'uri' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(uri)}'.")
			raise ex

		for character in uri:
			if character in FORBIDDEN_CHARACTERS or character.isspace() or not character.isprintable():
				text = _hidePassword(uri)
				ex =   URLError(f"Forbidden character when parsing URI {text!r}.")
				if character in text:
					ex.add_note(
						f"Character {character!r} is not allowed in a URI. Write it percent-encoded as "
						f"'{urlQuote(character, safe='')}'."
					)
				else:
					ex.add_note("The password holds a character, which is not allowed in a URI. Write it percent-encoded.")
				raise ex

		if not uri.isascii():
			raise URLError(f"Non-ASCII character when parsing URI {_hidePassword(uri)!r}.")
		elif (matches := URI_REGEXP.match(uri)) is None:
			ex = URLError(f"Missing scheme when parsing URI {_hidePassword(uri)!r}.")
			ex.add_note("A URI starts with a scheme followed by ':', e.g. 'mailto:'.")
			raise ex

		scheme =             matches.group("scheme")
		schemeSpecificPart = matches.group("schemeSpecificPart")
		if schemeSpecificPart.startswith("//") and scheme.upper() in Protocols.__members__:
			return URL.Parse(uri)
		elif scheme.lower() == "urn":
			return URN.Parse(uri)

		query = matches.group("query")
		return URI(
			scheme,
			schemeSpecificPart,
			None if query is None else cls._ParseQuery(query),
			matches.group("fragment")
		)

	@classmethod
	def _ParseQuery(cls, query: str) -> list[QueryParameter]:
		"""
		Parse a URI's query into its parameters.

		:rfc:`3986` puts no structure into a query; the common ``key=value`` pairs separated by ``&`` are read. A key
		written once becomes a :class:`KeyValuePair`, a key written several times a :class:`KeySequencePair` holding
		its values in order, at the position of its first occurrence. A parameter without ``=`` has the value ``None``;
		an empty query (``?``) has no parameters.

		:param query: The query, without the leading ``?``.
		:returns:     The parameters, in the order their keys first occur.
		"""
		if query == "":
			return []

		values: dict[str, list[Nullable[str]]] = {}
		for pair in query.split("&"):
			key, separator, value = pair.partition("=")
			if key in values:
				values[key].append(value if separator == "=" else None)
			else:
				values[key] = [value if separator == "=" else None]

		return [
			KeyValuePair(key, valueList[0]) if len(valueList) == 1 else KeySequencePair(key, valueList)
			for key, valueList in values.items()
		]

	def _FormatQueryAndFragment(self) -> str:
		"""
		Format the query and the fragment as they follow the rest of a URI.

		:returns: ``?query`` and ``#fragment``, each only if the URI has it.
		"""
		result = ""
		if self._query is not None:
			result = "?" + "&".join(str(parameter) for parameter in self._query.values())

		if self._fragment is not None:
			result = result + "#" + self._fragment

		return result

	def __str__(self) -> str:
		"""
		Formats the URI as it is written: ``scheme:scheme-specific-part[?query][#fragment]``.

		:returns: The URI.
		"""
		return f"{self._scheme}:{self._schemeSpecificPart}{self._FormatQueryAndFragment()}"


_Host = Host
"""Alias of :class:`Host` for annotations in a class with a property named ``Host``, which the class body binds."""

_Path = Path
"""Alias of :class:`Path` for annotations in a class with a property named ``Path``, which the class body binds."""


@export
class URL(URI):
	"""
	Represents a URL (Uniform Resource Locator) including scheme, host, credentials, path, query and fragment.

	.. code-block::

	   scheme://[user[:password]@]domain.tld[:port][/path/to/file][?query][#fragment]

	The syntax is the one of :rfc:`3986` (an absolute URI with an authority); ``file`` URLs follow :rfc:`8089`. A URL is
	a :class:`URI` whose scheme is one of :class:`Protocols` and whose scheme-specific part is split into user,
	password, host and path.
	"""

	_user:      Nullable[str]    #: User name of the URL's authority part.
	_password:  Nullable[str]    #: Password of the URL's authority part.
	_host:      Nullable[_Host]  #: Host name and port of the URL's authority part.
	_path:      _Path            #: Path part of the URL.

	def __init__(
		self,
		scheme:   Protocols,
		path:     Path,
		host:     Nullable[Host] = None,
		user:     Nullable[str] = None,
		password: Nullable[str] = None,
		query:    Nullable[Iterable[QueryParameter]] = None,
		fragment: Nullable[str] = None
	) -> None:
		"""
		Initializes a Uniform Resource Locator (URL).

		:param scheme:      Transport scheme to be used for a specified resource.
		:param path:        Path to the resource.
		:param host:        Optional, hostname where the resource is located.
		:param user:        Optional, username for basic authentication.
		:param password:    Optional, password for basic authentication.
		:param query:       Optional, the query's parameters. An empty iterable is an empty query (``?``).
		:param fragment:    Optional, fragment.
		:raises ValueError: If parameter 'scheme' is ``None``.
		:raises TypeError:  If parameter 'scheme' is not of type :class:`Protocols`.
		:raises TypeError:  If parameter 'path' is not of type :class:`Path`.
		:raises TypeError:  If parameter 'host' is not of type :class:`Host`.
		:raises TypeError:  If parameter 'user' is not of type :class:`str`.
		:raises TypeError:  If parameter 'password' is not of type :class:`str`.
		:raises TypeError:  If parameter 'query' is not iterable.
		:raises TypeError:  If an element of parameter 'query' is not of type :class:`QueryParameter`.
		:raises ValueError: If parameter 'query' holds a key twice. |br|
		                    A key with several values is a :class:`KeySequencePair`.
		:raises TypeError:  If parameter 'fragment' is not of type :class:`str`.
		"""
		super().__init__(scheme, None, query, fragment)

		if not isinstance(scheme, Protocols):
			ex = TypeError("Parameter 'scheme' is not of type 'Protocols'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(scheme)}'.")
			raise ex

		if user is not None and not isinstance(user, str):
			ex = TypeError("Parameter 'user' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(user)}'.")
			raise ex

		self._user = user

		if password is not None and not isinstance(password, str):
			ex = TypeError("Parameter 'password' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(password)}'.")
			raise ex

		self._password = password

		if host is not None and not isinstance(host, Host):
			ex = TypeError("Parameter 'host' is not of type 'Host'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(host)}'.")
			raise ex
		self._host = host

		if path is not None and not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		self._path = path

	@readonly
	def Scheme(self) -> Protocols:  # type: ignore[override]
		"""
		Read-only property to access the URL scheme (:attr:`_scheme`).

		A :class:`URI` answers its scheme's name; a URL answers the member of :class:`Protocols`, which also tells
		whether the scheme is secured (:attr:`~Protocols.IsEncrypted`).

		:returns: URL scheme of the URL.
		"""
		return self._scheme  # type: ignore[return-value]

	@readonly
	def SchemeSpecificPart(self) -> str:
		"""
		Read-only property to return the scheme-specific part, computed from the URL's parts.

		:returns: ``//``, the user information, the host and the path, e.g. ``//user@example.org:8080/api``.
		"""
		result = str(self._path)

		if self._host is not None:
			result = str(self._host) + result

		if self._user is not None:
			if self._password is not None:
				result = f"{self._user}:{self._password}@{result}"
			else:
				result = f"{self._user}@{result}"

		return "//" + result

	@readonly
	def User(self) -> Nullable[str]:
		"""
		Read-only property to access the optional username.

		:returns: Optional username within the URL.
		"""
		return self._user

	@readonly
	def Password(self) -> Nullable[str]:
		"""
		Read-only property to access the optional password.

		:returns: Optional password within a URL.
		"""
		return self._password

	@readonly
	def Host(self) -> Nullable[Host]:
		"""
		Read-only property to access the host part (hostname and port number) of the URL.

		:returns: The host part of the URL.
		"""
		return self._host

	@readonly
	def Path(self) -> Path:
		"""
		Read-only property to access the path part of the URL.

		:returns: Path part of the URL.
		"""
		return self._path

	# http://semaphore.plc2.de:5000/api/v1/semaphore?name=Riviera&foo=bar#page2
	@classmethod
	def Parse(  # type: ignore[override]
		cls,
		url:           str,
		*,
		iri:           bool = False,
		defaultScheme: Nullable[Protocols] = None,
		hideUsername:  bool = False
	) -> URL:
		"""
		Parse a URL string and returns the URL object.

		A URL starts with a scheme followed by ``://`` and a host, as :rfc:`3986` writes an absolute URI with an
		authority: ``https://example.org/path``. After the host and port, a path starts with a slash. Only a ``file`` or
		``unix`` URL may leave the host empty, and then names an absolute path: ``file:///etc/hosts``.

		With ``iri``, the string is read as an IRI (Internationalized Resource Identifier, :rfc:`3987`), which may hold
		Unicode characters. A Unicode host is converted to its A-labels by IDNA 2008 (:rfc:`5891`) after the mapping of
		`UTS #46 <https://www.unicode.org/reports/tr46/>`__, and every other non-ASCII character is percent-encoded as
		UTF-8 (:rfc:`RFC 3987, section 3.1 <3987#section-3.1>`). The URL object is an :rfc:`3986` URL either way:
		``https://www.müller.de/`` is read as ``https://www.xn--mller-kva.de/``. An error found in the converted URL
		names that URL, and a note names the IRI it was converted from.

		With ``defaultScheme``, a URL without ``scheme://`` gets that scheme prepended, as a browser does with what is typed
		into its address bar: ``www.example.org/path`` is read as ``https://www.example.org/path`` with
		``defaultScheme=Protocols.HTTPS``, ``//example.org/path`` (a network-path reference) as
		``https://example.org/path``. An error found in the completed URL names that URL, and a note names the scheme
		that was prepended. Strict parsing stays the default.

		The messages and notes of an error quote the URL with ``***`` instead of the password. With ``hideUsername``, the
		user name is replaced, too: ``https://***@example.org``. It's needed for a URL, whose user name is an access token.

		:param url:                     URL as string to be parsed.
		:param iri:                     Optional, read ``url`` as an IRI (Internationalized Resource Identifier,
		                                :rfc:`3987`) instead of a URL. Default: ``False``.
		:param defaultScheme:           Optional, scheme prepended to a URL without ``scheme://``. Default: ``None``, such a
		                                URL raises.
		:param hideUsername:            Optional, if ``True``, an error shows neither the password nor the user name.
		                                Default: ``False``.
		:returns:                       A URL object.
		:raises ValueError:             If parameter 'url' is ``None``.
		:raises TypeError:              If parameter 'url' is not of type :class:`str`.
		:raises ValueError:             If parameter 'iri' is ``None``.
		:raises TypeError:              If parameter 'iri' is not of type :class:`bool`.
		:raises TypeError:              If parameter 'defaultScheme' is not of type :class:`Protocols`.
		:raises ValueError:             If parameter 'hideUsername' is ``None``.
		:raises TypeError:              If parameter 'hideUsername' is not of type :class:`bool`.
		:raises URLError:               When the URL holds a character :rfc:`3986` forbids. |br|
		                                The note names the character and how to percent-encode it.
		                                If a hidden part holds the character, the note doesn't name it.
		:raises MissingDependencyError: When ``iri`` is set, the host holds a Unicode character, and the ``idna`` extra
		                                isn't installed.
		:raises URLError:               When ``iri`` is set and IDNA 2008 rejects the host. |br|
		                                The note gives the reason of the ``idna`` package.
		:raises URLError:               When the URL doesn't start with a scheme followed by ``://``. |br|
		                                For an SCP-like address (``user@host:path``), the notes offer
		                                :meth:`SCPAddress.Parse` and give its ``ssh://`` URL.
		:raises URLError:               When the user name or password holds an ``@``, which isn't percent-encoded. |br|
		                                The note gives the percent-encoded character.
		:raises URLError:               When a ``file`` URL names a drive letter as its host. |br|
		                                The note gives the URL with the drive letter in the path.
		:raises URLError:               When the URL has a ``:`` after the host, but no port. |br|
		                                The note gives the URL without the ``:``.
		:raises URLError:               When the port isn't a number. |br|
		                                The note gives the URL with a path after ``/`` instead, or how the delimiters of a
		                                URL are written in a password.
		:raises URLError:               When syntax does not match. |br|
		                                If the URL holds a Unicode character, the note offers ``iri=True``.
		:raises URLError:               When the URL names a scheme that is not in :class:`Protocols`. |br|
		                                The note lists the known schemes.
		:raises URLError:               When the URL names no host, and isn't a ``file`` or ``unix`` URL without user and
		                                port.
		:raises URLError:               When a ``file`` or ``unix`` URL names neither a host nor a path.
		:raises URLError:               When the port is out of range 0..65535.
		"""
		if url is None:
			raise ValueError("Parameter 'url' is None.")
		elif not isinstance(url, str):
			ex = TypeError("Parameter 'url' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(url)}'.")
			raise ex

		for name, value in (
			("iri",          iri),
			("hideUsername", hideUsername)
		):
			if value is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(value, bool):
				ex = TypeError(f"Parameter '{name}' is not of type 'bool'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
				raise ex

		if defaultScheme is not None:
			if not isinstance(defaultScheme, Protocols):
				ex = TypeError("Parameter 'defaultScheme' is not of type 'Protocols'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(defaultScheme)}'.")
				raise ex
			elif _SCHEME_PREFIX.match(url) is None:
				scheme =    defaultScheme.name.lower()  # type: ignore[union-attr]
				completed = f"{scheme}:{url}" if url.startswith("//") else f"{scheme}://{url}"
				try:
					return cls.Parse(completed, iri=iri, hideUsername=hideUsername)
				except URLError as ex:
					ex.add_note(f"Scheme '{scheme}' was prepended to {_hidePassword(url, hideUsername=hideUsername)!r}.")
					raise

		for character in url:
			if character in FORBIDDEN_CHARACTERS or character.isspace() or not character.isprintable():
				text = _hidePassword(url, hideUsername=hideUsername)
				ex =   URLError(f"Forbidden character when parsing URL {text!r}.")
				if character in text:
					ex.add_note(
						f"Character {character!r} is not allowed in a URL. Write it percent-encoded as "
						f"'{urlQuote(character, safe='')}'."
					)
				else:
					ex.add_note("A hidden part holds a character, which is not allowed in a URL. Write it percent-encoded.")
				raise ex

		if iri and not url.isascii() and (parts := _IRI_HOST.match(url)) is not None:
			host = parts["host"]
			if not host.isascii():
				try:
					from idna import IDNAError, encode as idnaEncode
				except ImportError as ex:
					raise MissingDependencyError(dependency="idna", extra="idna") from ex

				idnaError = None
				try:
					host = idnaEncode(host, uts46=True).decode("ascii")
				except IDNAError as cause:
					idnaError = cause

				if idnaError is not None:
					hostText = _hidePassword(url, *parts.span("host"), hideUsername)
					text =     _hidePassword(url, hideUsername=hideUsername)
					ex =       URLError(f"Host {hostText!r} is no domain name of IDNA 2008 when parsing IRI {text!r}.")
					if hostText != host:
						# IDNA's message quotes the host, which is a part of the password here.
						raise ex

					ex.add_note(f"IDNA: {idnaError}")
					raise ex from idnaError

			prefix = urlQuote(parts["prefix"], safe=punctuation)
			rest =   urlQuote(parts["rest"], safe=punctuation)
			try:
				return cls.Parse(prefix + host + rest, hideUsername=hideUsername)
			except URLError as ex:
				ex.add_note(f"Converted from IRI {_hidePassword(url, hideUsername=hideUsername)!r}.")
				raise

		if (matches := URL_REGEXP.match(url)) is not None:
			scheme =    matches.group("scheme")
			user =      matches.group("user")
			password =  matches.group("password")
			host =      matches.group("host")

			port = matches.group("port")
			if port is not None:
				port =    int(port)
			path =      matches.group("path")
			query =     matches.group("query")
			fragment =  matches.group("fragment")

			try:
				scheme = Protocols[scheme.upper()]
			except KeyError as ex:
				text =  _hidePassword(url, hideUsername=hideUsername)
				error = URLError(f"Unknown scheme '{scheme}' when parsing URL '{text}'.")
				error.add_note(f"Known schemes: {', '.join(name.lower() for name in Protocols.__members__)}.")
				raise error from ex

			if host is None:
				if user is not None or port is not None or (scheme is not Protocols.FILE and scheme is not Protocols.UNIX):
					ex = URLError(f"Missing host when parsing URL {_hidePassword(url, hideUsername=hideUsername)!r}.")
					ex.add_note("Only a 'file' or 'unix' URL may leave the host empty, e.g. 'file:///etc/hosts'.")
					raise ex
				elif path == "":
					ex = URLError(f"Missing path when parsing URL {_hidePassword(url, hideUsername=hideUsername)!r}.")
					ex.add_note("A 'file' or 'unix' URL without a host names an absolute path, e.g. 'file:///etc/hosts'.")
					raise ex

			if port is not None and port > 65535:
				portText = _hidePassword(url, *matches.span("port"), hideUsername)
				text =     _hidePassword(url, hideUsername=hideUsername)
				raise URLError(f"Port {portText} is out of range 0..65535 when parsing URL {text!r}.")

			hostObj =    None if host is None else Host(host, port)
			pathObj =    Path.Parse(path, hostObj)
			parameters = None if query is None else cls._ParseQuery(query)

			return cls(
				scheme,
				pathObj,
				hostObj,
				user,
				password,
				parameters,
				fragment
			)

		if _SCHEME_PREFIX.match(url) is None:
			text = _hidePassword(url, hideUsername=hideUsername)
			ex =   URLError(f"Missing scheme when parsing URL {text!r}.")
			if (
				(scpLike := SCP_ADDRESS_REGEXP.match(url)) is not None
				and scpLike.group("user") is not None
				and len(scpLike.group("host")) > 1
			):
				ex.add_note("An SCP-like address 'user@host:path' (Git, scp) is no URL. Read it with 'SCPAddress.Parse'.")
				if text == url:
					ex.add_note(f"As URL: '{SCPAddress.Parse(url).ToURL()}'.")
			else:
				ex.add_note("A URL starts with a scheme followed by '://', e.g. 'https://'.")
			raise ex

		if (userMatch := _USER_INFORMATION.match(url)) is not None and "@" in userMatch.group("userInformation"):
			text = _hidePassword(url, hideUsername=hideUsername)
			ex =   URLError(f"Unescaped '@' in user name or password when parsing URL {text!r}.")
			ex.add_note("An '@' separates user name and password from the host. Within them, write it as '%40'.")
			raise ex

		portMatch = _PORT.match(url)
		port =      None if portMatch is None else portMatch.group("port")
		if port is not None and not port.isdigit() and "@" not in port:
			host =   portMatch.group("host")
			text =   _hidePassword(url, hideUsername=hideUsername)
			prefix = _hidePassword(url, *portMatch.span("prefix"), hideUsername)
			rest =   _hidePassword(url, portMatch.start("port"), hideUsername=hideUsername)
			if port == "" and len(host) == 1 and host.isalpha() and portMatch.group("scheme").lower() == "file":
				hostText = _hidePassword(url, *portMatch.span("host"), hideUsername)
				ex =       URLError(f"Drive letter '{hostText}' as host when parsing URL {text!r}.")
				ex.add_note(f"A drive letter belongs to the path: 'file:///{hostText}:{rest}'.")
			elif port == "":
				ex = URLError(f"Missing port after ':' when parsing URL {text!r}.")
				ex.add_note(f"Without ':', the URL is '{prefix}{rest}'.")
			else:
				portText = _hidePassword(url, *portMatch.span("port"), hideUsername)
				ex =       URLError(f"Port '{portText}' is not a number when parsing URL {text!r}.")
				if portText == port:
					ex.add_note(f"With a path after '/' instead, the URL is '{prefix}/{rest}'.")
				else:
					ex.add_note("In a password, write '/' as '%2F', '?' as '%3F', and '#' as '%23'.")
			raise ex

		ex = URLError(f"Syntax error when parsing URL {_hidePassword(url, hideUsername=hideUsername)!r}.")
		if not url.isascii():
			ex.add_note("A URL holds ASCII characters only. Read an IRI, which holds Unicode characters, with 'iri=True'.")
		raise ex

	@classmethod
	def _CheckRelativeReference(cls, reference: str) -> None:
		"""
		Check a string names a resource below a URL.

		A relative reference of :rfc:`3986` names no scheme and no authority: it starts with no ``//``, and the first
		segment of its path holds no ``:``, which is the ``path-noscheme`` rule. A complete URL is read by
		:meth:`Parse` instead of being appended to another.

		:param reference: The right side of the ``/`` operator.
		:raises URLError: When the reference names a scheme or an authority.
		:raises URLError: When the reference holds a character :rfc:`3986` forbids. |br|
		                  The note names the character and how to percent-encode it.
		                  If the password holds the character, the note doesn't name it.
		"""
		path = reference.partition("#")[0].partition("?")[0]
		if path.startswith("//"):
			error = URLError(f"Relative reference '{_hidePassword(reference)}' names an authority.")
			error.add_note("A reference below a URL carries no host, user, password or port.")
			error.add_note("Read a complete URL with 'URL.Parse' instead of appending it.")
			raise error
		elif ":" in path.split(Path.ELEMENT_DELIMITER, 1)[0]:
			error = URLError(f"Relative reference '{_hidePassword(reference)}' names a scheme.")
			error.add_note("The first element of a relative path carries no ':' - it would read as a scheme.")
			error.add_note("Read a complete URL with 'URL.Parse' instead of appending it. Write a ':' further down "
			               "the path percent-encoded as '%3A'.")
			raise error

		for character in reference:
			if character in FORBIDDEN_CHARACTERS or character.isspace() or not character.isprintable():
				text =  _hidePassword(reference)
				error = URLError(f"Relative reference '{text}' holds a forbidden character.")
				if character in text:
					error.add_note(
						f"Character {character!r} is not allowed in a URL. Write it percent-encoded as "
						f"'{urlQuote(character, safe='')}'."
					)
				else:
					error.add_note("The password holds a character, which is not allowed in a URL. Write it percent-encoded.")
				raise error

	def __truediv__(self, other: Union[str, Path]) -> URL:
		"""
		Return this URL with a resource below it.

		The right side is a **relative reference**: its path is appended below this URL's, and it brings its own query
		and fragment, which this URL's are not carried into - :rfc:`3986` resolves a reference the same way. A path
		that starts with a slash names where it starts itself and replaces this URL's path.

		.. code-block:: python

		   URL.Parse("https://example.org/api/v3") / "things/4711?fields=name"
		   # https://example.org/api/v3/things/4711?fields=name

		:param other:      The resource below this URL, as a string to parse or as a :class:`Path`.
		:returns:          A new URL naming that resource.
		:raises TypeError: If parameter 'other' is neither of type :class:`str` nor of type :class:`Path`.
		:raises URLError:  When the right side names a scheme or an authority instead of a resource.
		:raises URLError:  When the right side holds a character :rfc:`3986` forbids. |br|
		                   The note names the character and how to percent-encode it.
		                   If the password holds the character, the note doesn't name it.
		"""
		if isinstance(other, str):
			self._CheckRelativeReference(other)

			resource, fragmentSeparator, fragment = other.partition("#")
			resource, querySeparator, query =       resource.partition("?")
			parameters = None if querySeparator == "" else self._ParseQuery(query)
			fragment =   None if fragmentSeparator == "" else fragment
		elif isinstance(other, Path):
			resource =   other
			parameters = None
			fragment =   None
		else:
			ex = TypeError("Second operand is not supported by / operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: 'str' or 'Path'.")
			raise ex

		# A relative path below an empty path starts with a slash (RFC 3986, section 5.2.3).
		path = Path.Parse("/", self._host) if str(self._path) == "" else self._path

		return self.__class__(
			scheme=self._scheme,
			path=path / resource,
			host=self._host,
			user=self._user,
			password=self._password,
			query=parameters,
			fragment=fragment
		)

	def __str__(self) -> str:
		"""
		Formats the URL object as a string representation.

		:returns: Formatted URL object.
		"""
		result = self.SchemeSpecificPart

		# 'Protocols' is a 'Flag', so a single member and a combination both have a name; only 'Protocols(0)' has
		# none - and a scheme without any flag is no scheme, so it renders nothing either way.
		if (scheme := self._scheme.name) is not None:  # type: ignore[union-attr]
			result = scheme.lower() + ":" + result

		return result + self._FormatQueryAndFragment()

	def WithoutCredentials(self) -> URL:
		"""
		Returns a URL object without credentials (username and password).

		:returns: New URL object without credentials.
		"""
		return self.__class__(
			scheme=self._scheme,
			path=self._path,
			host=self._host,
			query=None if self._query is None else self._query.values(),
			fragment=self._fragment
		)

	def WithoutTrailingSlash(self) -> URL:
		"""
		Returns a URL object whose path doesn't end in a slash.

		A URL's element delimiter is the slash, so this is :meth:`~pyTooling.GenericPath.PathMixin.WithoutTrailingDelimiter`
		applied to the URL's path. A trailing slash is an empty last element, so ``https://example.org/api/v3/`` and
		``https://example.org/api/v3`` differ although they usually address the same resource. A URL that is composed
		with a path below it wants the latter, or the composition yields a double slash.

		:returns: New URL object without a trailing slash, or this URL, if its path has none.

		.. seealso::

		   :meth:`~pyTooling.GenericPath.PathMixin.WithoutTrailingDelimiter`
		      |rarr| What it does to the path, and what it leaves alone.
		"""
		if (path := self._path.WithoutTrailingDelimiter()) is self._path:
			return self

		return self.__class__(
			scheme=self._scheme,
			path=path,
			host=self._host,
			user=self._user,
			password=self._password,
			query=None if self._query is None else self._query.values(),
			fragment=self._fragment
		)


@export
class URN(URI):
	"""
	Represents a URN (Uniform Resource Name, :rfc:`8141`): a namespace and a name in it, which names a resource without
	locating it.

	.. code-block::

	   urn:<namespace-id>:<namespace-specific-string>[?+r-component][?=q-component][#f-component]

	The namespace identifier (``isbn``, ``ietf``, ``uuid``, ...) decides the structure of the namespace-specific string;
	a ``:`` in it separates parts only by that namespace's rules, so a URN is no hierarchical path. The r-component
	(``?+``) carries parameters for a resolver, the q-component (``?=``) parameters for the named resource - read as
	``key=value`` pairs into :attr:`Query` -, and the f-component (``#``) is a fragment.
	"""

	_namespaceID:             str            #: Namespace identifier, e.g. ``isbn``.
	_namespaceSpecificString: str            #: Name within the namespace, e.g. ``0451450523``.
	_resolution:              Nullable[str]  #: The r-component, without ``?+``; ``None`` if the URN has none.

	def __init__(
		self,
		namespaceID:             str,
		namespaceSpecificString: str,
		resolution:              Nullable[str] = None,
		query:                   Nullable[Iterable[QueryParameter]] = None,
		fragment:                Nullable[str] = None
	) -> None:
		"""
		Initializes a Uniform Resource Name (URN).

		:param namespaceID:             Namespace identifier, e.g. ``isbn``.
		:param namespaceSpecificString: Name within the namespace, e.g. ``0451450523``.
		:param resolution:              Optional, the r-component, without ``?+``.
		:param query:                   Optional, the q-component's parameters.
		:param fragment:                Optional, the f-component.
		:raises ValueError:             If parameter 'namespaceID' is ``None``.
		:raises TypeError:              If parameter 'namespaceID' is not of type :class:`str`.
		:raises ValueError:             If parameter 'namespaceID' is no namespace identifier of :rfc:`8141`. |br|
		                                A namespace identifier has 2 to 32 letters, digits or ``-``, and neither starts nor
		                                ends with ``-``.
		:raises ValueError:             If parameter 'namespaceSpecificString' is ``None``.
		:raises TypeError:              If parameter 'namespaceSpecificString' is not of type :class:`str`.
		:raises ValueError:             If parameter 'namespaceSpecificString' is empty.
		:raises TypeError:              If parameter 'resolution' is not of type :class:`str`.
		:raises TypeError:              If parameter 'query' is not iterable.
		:raises TypeError:              If an element of parameter 'query' is not of type :class:`QueryParameter`.
		:raises ValueError:             If parameter 'query' holds a key twice. |br|
		                                A key with several values is a :class:`KeySequencePair`.
		:raises TypeError:              If parameter 'fragment' is not of type :class:`str`.
		"""
		super().__init__("urn", None, query, fragment)

		if namespaceID is None:
			raise ValueError("Parameter 'namespaceID' is None.")
		elif not isinstance(namespaceID, str):
			ex = TypeError("Parameter 'namespaceID' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(namespaceID)}'.")
			raise ex
		elif _NAMESPACE_ID.fullmatch(namespaceID) is None:
			ex = ValueError("Parameter 'namespaceID' is no namespace identifier.")
			ex.add_note(
				f"Got value '{namespaceID}'. A namespace identifier has 2 to 32 letters, digits or '-', and neither starts "
				f"nor ends with '-'."
			)
			raise ex

		if namespaceSpecificString is None:
			raise ValueError("Parameter 'namespaceSpecificString' is None.")
		elif not isinstance(namespaceSpecificString, str):
			ex = TypeError("Parameter 'namespaceSpecificString' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(namespaceSpecificString)}'.")
			raise ex
		elif namespaceSpecificString == "":
			raise ValueError("Parameter 'namespaceSpecificString' is empty.")

		if resolution is not None and not isinstance(resolution, str):
			ex = TypeError("Parameter 'resolution' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(resolution)}'.")
			raise ex

		self._namespaceID =             namespaceID
		self._namespaceSpecificString = namespaceSpecificString
		self._resolution =              resolution

	@readonly
	def NamespaceID(self) -> str:
		"""
		Read-only property to access the namespace identifier (:attr:`_namespaceID`).

		:rfc:`8141` compares it case-insensitively; it is kept as written.

		:returns: The namespace identifier, e.g. ``isbn``.
		"""
		return self._namespaceID

	@readonly
	def NamespaceSpecificString(self) -> str:
		"""
		Read-only property to access the namespace-specific string (:attr:`_namespaceSpecificString`).

		:returns: The name within the namespace, e.g. ``0451450523`` in ``urn:isbn:0451450523``.
		"""
		return self._namespaceSpecificString

	@readonly
	def Resolution(self) -> Nullable[str]:
		"""
		Read-only property to access the r-component (:attr:`_resolution`).

		:returns: The r-component without ``?+``, ``None`` if the URN has none.
		"""
		return self._resolution

	@readonly
	def SchemeSpecificPart(self) -> str:
		"""
		Read-only property to return the scheme-specific part, computed from the URN's parts.

		:returns: The namespace identifier and the namespace-specific string, separated by ``:``.
		"""
		return f"{self._namespaceID}:{self._namespaceSpecificString}"

	@classmethod
	def Parse(cls, urn: str) -> URN:
		"""
		Parse a URN string and return the URN object.

		The URN is read by :rfc:`8141` (:data:`URN_PATTERN`): ``urn:`` (in any case), the namespace identifier, ``:``,
		the namespace-specific string, then an optional r-component (``?+``), q-component (``?=``) and f-component
		(``#``), in that order. The q-component is read as ``key=value`` pairs, as a URL's query.

		:param urn:         The URN.
		:returns:           The URN object.
		:raises ValueError: If parameter 'urn' is ``None``.
		:raises TypeError:  If parameter 'urn' is not of type :class:`str`.
		:raises URLError:   When the URN holds a character :rfc:`3986` forbids, which is not allowed in a URN. |br|
		                    The note names the character and how to write it percent-encoded.
		                    If the password holds the character, the note doesn't name it.
		:raises URLError:   When the string doesn't start with ``urn:``.
		:raises URLError:   When the namespace identifier is invalid. |br|
		                    A namespace identifier has 2 to 32 letters, digits or ``-``, and neither starts nor ends with
		                    ``-``.
		:raises URLError:   When the namespace-specific string is missing or empty.
		:raises URLError:   When syntax does not match.
		"""
		if urn is None:
			raise ValueError("Parameter 'urn' is None.")
		elif not isinstance(urn, str):
			ex = TypeError("Parameter 'urn' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(urn)}'.")
			raise ex

		for character in urn:
			if character in FORBIDDEN_CHARACTERS or character.isspace() or not character.isprintable():
				text = _hidePassword(urn)
				ex =   URLError(f"Forbidden character when parsing URN {text!r}.")
				if character in text:
					ex.add_note(
						f"Character {character!r} is not allowed in a URN. Write it percent-encoded as "
						f"'{urlQuote(character, safe='')}'."
					)
				else:
					ex.add_note("The password holds a character, which is not allowed in a URN. Write it percent-encoded.")
				raise ex

		if urn[:4].lower() != "urn:":
			raise URLError(f"Missing 'urn:' when parsing URN {_hidePassword(urn)!r}.")
		elif (matches := URN_REGEXP.match(urn)) is None:
			namespaceID, _, namespaceSpecificString = urn[4:].partition(":")
			if _NAMESPACE_ID.fullmatch(namespaceID) is None:
				ex = URLError(f"Invalid namespace identifier {namespaceID!r} when parsing URN {urn!r}.")
				ex.add_note("A namespace identifier has 2 to 32 letters, digits or '-', and neither starts nor ends with '-'.")
				raise ex
			elif namespaceSpecificString == "":
				raise URLError(f"Missing namespace-specific string when parsing URN {urn!r}.")

			raise URLError(f"Syntax error when parsing URN {urn!r}.")

		query = matches.group("query")
		return cls(
			matches.group("namespaceID"),
			matches.group("namespaceSpecificString"),
			matches.group("resolution"),
			None if query is None else cls._ParseQuery(query),
			matches.group("fragment")
		)

	def __str__(self) -> str:
		"""
		Formats the URN as it is written: ``urn:<namespace-id>:<namespace-specific-string>[?+r][?=q][#f]``.

		:returns: The URN.
		"""
		result = f"urn:{self._namespaceID}:{self._namespaceSpecificString}"

		if self._resolution is not None:
			result = f"{result}?+{self._resolution}"

		if self._query is not None:
			result = result + "?=" + "&".join(str(parameter) for parameter in self._query.values())

		if self._fragment is not None:
			result = f"{result}#{self._fragment}"

		return result


@export
class SCPAddress(metaclass=ExtendedType, slots=True):
	"""
	Represents an SCP-like address of a remote file or repository: a host, an optional user and a path.

	.. code-block::

	   [user@]host:[path]

	scp, rsync and Git write a remote location this way (`scp(1) <https://man.openbsd.org/scp.1>`__, Git's *scp-like
	syntax*). It is no URL - it has no scheme, no port, no query and no fragment -, and its path is read differently:
	a **relative** path starts in the user's home directory, an absolute one at the root. :meth:`ToURL` converts it to
	the ``ssh://`` URL naming the same location.

	.. seealso::

	   :class:`URL`
	      |rarr| A URL, which names a scheme and may name a port.
	"""

	_user: Nullable[str]  #: User name, ``None`` if the address names none.
	_host: _Host          #: Host name; an SCP-like address has no port.
	_path: _Path          #: Path on the host; a relative path starts in the user's home directory.

	def __init__(self, host: Host, path: Path, user: Nullable[str] = None) -> None:
		"""
		Initializes an SCP-like address.

		:param host:        Host the file or repository is located on.
		:param path:        Path on the host. A relative path starts in the user's home directory.
		:param user:        Optional, user name to log in with. Default: the SSH client's default user.
		:raises ValueError: If parameter 'host' is ``None``.
		:raises TypeError:  If parameter 'host' is not of type :class:`Host`.
		:raises ValueError: If parameter 'host' names a port. |br|
		                    An SCP-like address has no port; an ``ssh://`` URL has.
		:raises ValueError: If parameter 'path' is ``None``.
		:raises TypeError:  If parameter 'path' is not of type :class:`Path`.
		:raises TypeError:  If parameter 'user' is not of type :class:`str`.
		"""
		if host is None:
			raise ValueError("Parameter 'host' is None.")
		elif not isinstance(host, Host):
			ex = TypeError("Parameter 'host' is not of type 'Host'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(host)}'.")
			raise ex
		elif host._port is not None:
			ex = ValueError("Parameter 'host' names a port.")
			ex.add_note(f"Got port '{host._port}'. An SCP-like address has no port; an 'ssh://' URL has.")
			raise ex

		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if user is not None and not isinstance(user, str):
			ex = TypeError("Parameter 'user' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(user)}'.")
			raise ex

		self._host = host
		self._path = path
		self._user = user

	@readonly
	def User(self) -> Nullable[str]:
		"""
		Read-only property to access the optional user name (:attr:`_user`).

		:returns: The user name, ``None`` if the address names none.
		"""
		return self._user

	@readonly
	def Host(self) -> Host:
		"""
		Read-only property to access the host (:attr:`_host`).

		:returns: The host the file or repository is located on.
		"""
		return self._host

	@readonly
	def Path(self) -> Path:
		"""
		Read-only property to access the path on the host (:attr:`_path`).

		:returns: The path; a relative path starts in the user's home directory.
		"""
		return self._path

	@classmethod
	def Parse(cls, address: str) -> SCPAddress:
		"""
		Parse an SCP-like address string and return the address object.

		The address is ``[user@]host:[path]``, as :data:`SCP_ADDRESS_PATTERN` reads it: a host name or a bracketed IPv6
		address, followed by ``:``; the path after it may be empty (the home directory). As in Git, the first ``:``
		separates the host, so the part before it holds no ``/``.

		:param address:     The SCP-like address.
		:returns:           The address object.
		:raises ValueError: If parameter 'address' is ``None``.
		:raises TypeError:  If parameter 'address' is not of type :class:`str`.
		:raises URLError:   When the address names a scheme followed by ``://``. |br|
		                    The note offers :meth:`URL.Parse`.
		:raises URLError:   When a single letter stands where the host is - a Windows drive letter.
		:raises URLError:   When syntax does not match.
		"""
		if address is None:
			raise ValueError("Parameter 'address' is None.")
		elif not isinstance(address, str):
			ex = TypeError("Parameter 'address' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(address)}'.")
			raise ex

		if _SCHEME_PREFIX.match(address) is not None:
			ex = URLError(f"URL instead of an SCP-like address when parsing {_hidePassword(address)!r}.")
			ex.add_note("An address with a scheme followed by '://' is a URL. Read it with 'URL.Parse'.")
			raise ex
		elif (matches := SCP_ADDRESS_REGEXP.match(address)) is None:
			raise URLError(f"Syntax error when parsing SCP-like address {_hidePassword(address)!r}.")

		host = matches.group("host")
		if len(host) == 1 and host.isalpha():
			text = _hidePassword(address)
			raise URLError(f"Drive letter '{host}' instead of a host when parsing SCP-like address {text!r}.")

		hostObj = Host(host)
		return cls(hostObj, Path.Parse(matches.group("path"), hostObj), matches.group("user"))

	def ToURL(self) -> URL:
		"""
		Convert the address to the ``ssh://`` URL naming the same location.

		An absolute path becomes the URL's path. A relative path starts in the user's home directory, which a URL can't
		express; Git spells it ``/~/`` - ``git@github.com:org/repo.git`` becomes
		``ssh://git@github.com/~/org/repo.git`` -, and a path starting with ``~user`` keeps it:
		``host:~user/repo`` becomes ``ssh://host/~user/repo``. Not every SSH server understands ``~``; Git does.
		Characters a URL can't hold are percent-encoded.

		:returns: The ``ssh://`` URL.
		"""
		path = str(self._path)
		if self._path._isAbsolute:
			urlPath = path
		elif path == "":
			urlPath = "/~"
		elif path.startswith("~"):
			urlPath = f"/{path}"
		else:
			urlPath = f"/~/{path}"

		return URL(
			Protocols.SSH,
			Path.Parse(urlQuote(urlPath, safe="/!$&'()*+,;=:@~"), self._host),
			self._host,
			None if self._user is None else urlQuote(self._user, safe="!$&'()*+,;=")
		)

	def __str__(self) -> str:
		"""
		Formats the address as it is written: ``[user@]host:[path]``.

		:returns: The SCP-like address.
		"""
		if self._user is None:
			return f"{self._host}:{self._path}"

		return f"{self._user}@{self._host}:{self._path}"


_URL = URL
"""Alias of :class:`URL` for annotations in a class with a property named ``URL``, which the class body binds."""


@export
class DOI(metaclass=ExtendedType, slots=True):
	"""
	Represents a Digital Object Identifier (DOI name): a prefix naming the registrant and a suffix chosen by it.

	.. code-block::

	   <directory-indicator>.<registrant-code>/<suffix>      e.g. 10.1109/IEEESTD.2019.8938196

	The syntax is the one of the `DOI Handbook <https://www.doi.org/doi_handbook/>`__ (chapter *Syntax of the DOI
	Name*): the prefix is a directory indicator (``10`` for every DOI name today) and a registrant code, both of digits;
	the suffix is any sequence of Unicode graphic characters. Two DOI names are equal, if they differ only in the case of
	the letters ``A`` to ``Z``; other letters are compared as they are. :attr:`URL` is the DOI name's HTTP proxy form,
	which resolves it.

	.. seealso::

	   :class:`URN`
	      |rarr| A URN, another name for a resource, which doesn't locate it.
	"""

	_directoryIndicator: str  #: The directory indicator, ``10`` for every DOI name today.
	_registrantCode:     str  #: The registrant code, e.g. ``1109``, or ``500.100`` with further parts.
	_suffix:             str  #: The suffix, e.g. ``IEEESTD.2019.8938196``.

	def __init__(self, registrantCode: str, suffix: str, *, directoryIndicator: str = "10") -> None:
		"""
		Initializes a Digital Object Identifier (DOI name).

		:param registrantCode:     The registrant code, e.g. ``1109``; it may have further ``.``-separated parts, e.g.
		                           ``500.100``.
		:param suffix:             The suffix, e.g. ``IEEESTD.2019.8938196``.
		:param directoryIndicator: Optional, the directory indicator. Default: ``10``.
		:raises ValueError:        If parameter 'registrantCode' is ``None``.
		:raises TypeError:         If parameter 'registrantCode' is not of type :class:`str`.
		:raises ValueError:        If parameter 'registrantCode' is no registrant code. |br|
		                           A registrant code is digits, optionally followed by ``.`` and further digits.
		:raises ValueError:        If parameter 'suffix' is ``None``.
		:raises TypeError:         If parameter 'suffix' is not of type :class:`str`.
		:raises ValueError:        If parameter 'suffix' is empty.
		:raises ValueError:        If parameter 'suffix' holds a character, which is no Unicode graphic character. |br|
		                           Control and format characters and line or paragraph separators are no graphic
		                           characters.
		:raises ValueError:        If parameter 'directoryIndicator' is ``None``.
		:raises TypeError:         If parameter 'directoryIndicator' is not of type :class:`str`.
		:raises ValueError:        If parameter 'directoryIndicator' is no directory indicator. |br|
		                           A directory indicator is digits.
		"""
		if registrantCode is None:
			raise ValueError("Parameter 'registrantCode' is None.")
		elif not isinstance(registrantCode, str):
			ex = TypeError("Parameter 'registrantCode' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(registrantCode)}'.")
			raise ex
		elif _DOI_REGISTRANT_CODE.fullmatch(registrantCode) is None:
			ex = ValueError("Parameter 'registrantCode' is no registrant code.")
			ex.add_note(
				f"Got value '{registrantCode}'. A registrant code is digits, optionally followed by '.' and further digits."
			)
			raise ex

		if suffix is None:
			raise ValueError("Parameter 'suffix' is None.")
		elif not isinstance(suffix, str):
			ex = TypeError("Parameter 'suffix' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(suffix)}'.")
			raise ex
		elif suffix == "":
			raise ValueError("Parameter 'suffix' is empty.")

		for character in suffix:
			category = unicodeCategory(character)
			if category[0] == "C" or category == "Zl" or category == "Zp":
				ex = ValueError("Parameter 'suffix' holds a character, which is no graphic character.")
				ex.add_note(f"Got character {character!r} (U+{ord(character):04X}, category '{category}').")
				raise ex

		if directoryIndicator is None:
			raise ValueError("Parameter 'directoryIndicator' is None.")
		elif not isinstance(directoryIndicator, str):
			ex = TypeError("Parameter 'directoryIndicator' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(directoryIndicator)}'.")
			raise ex
		elif _DOI_DIRECTORY_INDICATOR.fullmatch(directoryIndicator) is None:
			ex = ValueError("Parameter 'directoryIndicator' is no directory indicator.")
			ex.add_note(f"Got value '{directoryIndicator}'. A directory indicator is digits.")
			raise ex

		self._directoryIndicator = directoryIndicator
		self._registrantCode =     registrantCode
		self._suffix =             suffix

	@readonly
	def DirectoryIndicator(self) -> str:
		"""
		Read-only property to access the directory indicator (:attr:`_directoryIndicator`).

		:returns: The directory indicator, ``10`` for every DOI name today.
		"""
		return self._directoryIndicator

	@readonly
	def RegistrantCode(self) -> str:
		"""
		Read-only property to access the registrant code (:attr:`_registrantCode`).

		:returns: The registrant code, e.g. ``1109``; it may have further ``.``-separated parts, e.g. ``500.100``.
		"""
		return self._registrantCode

	@readonly
	def Suffix(self) -> str:
		"""
		Read-only property to access the suffix (:attr:`_suffix`).

		:returns: The suffix, e.g. ``IEEESTD.2019.8938196``.
		"""
		return self._suffix

	@readonly
	def Prefix(self) -> str:
		"""
		Read-only property to return the prefix, the directory indicator and the registrant code separated by ``.``.

		:returns: The prefix, e.g. ``10.1109``.
		"""
		return f"{self._directoryIndicator}.{self._registrantCode}"

	@readonly
	def URL(self) -> _URL:
		"""
		Read-only property to return the DOI name's HTTP proxy form, the URL resolving it.

		Prefix and suffix are percent-encoded separately (UTF-8): letters, digits and ``-._~!$&'()*+;=:@`` stay, every
		other character is encoded - also ``/``, ``#``, ``%`` and ``,`` in the suffix.

		:returns: A URL ``https://doi.org/<prefix>/<suffix>``.
		"""
		prefix = urlQuote(f"{self._directoryIndicator}.{self._registrantCode}", safe=_DOI_SAFE)
		suffix = urlQuote(self._suffix, safe=_DOI_SAFE)
		return URL.Parse(f"{DOI_RESOLVER}{prefix}/{suffix}")

	@classmethod
	def Parse(cls, doi: str) -> DOI:
		"""
		Parse a DOI name in one of its forms and return the DOI object.

		Accepted are the DOI name itself (``10.1109/IEEESTD.2019.8938196``), the URI form (``doi:10.1109/...``), the
		URN form (``urn:doi:10.1109/...``) and the HTTP proxy form (``https://doi.org/10.1109/...``, also with
		``http://`` or the deprecated host ``dx.doi.org``). The URI, URN and proxy forms are percent-decoded; the DOI name
		itself is taken as it is, as ``%`` is a valid character of a DOI name. The prefix is split into the directory
		indicator and the registrant code at its first ``.``.

		:param doi:         The DOI name in one of its forms.
		:returns:           The DOI object.
		:raises ValueError: If parameter 'doi' is ``None``.
		:raises TypeError:  If parameter 'doi' is not of type :class:`str`.
		:raises URLError:   When the DOI name has no ``/`` between prefix and suffix.
		:raises URLError:   When the prefix is no DOI prefix. |br|
		                    A DOI prefix is a directory indicator and a registrant code of digits, separated by ``.``.
		:raises URLError:   When the suffix is empty or holds a character, which is no graphic character.
		"""
		if doi is None:
			raise ValueError("Parameter 'doi' is None.")
		elif not isinstance(doi, str):
			ex = TypeError("Parameter 'doi' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(doi)}'.")
			raise ex

		name =      doi
		lowerName = doi.lower()
		for form in _DOI_FORMS:
			if lowerName.startswith(form):
				name = urlUnquote(doi[len(form):])
				break

		prefix, separator, suffix = name.partition("/")
		if separator == "":
			raise URLError(f"Missing '/' between prefix and suffix when parsing DOI {_hidePassword(doi)!r}.")
		elif (matches := _DOI_PREFIX.fullmatch(prefix)) is None:
			prefixText = _hidePassword(name, 0, len(prefix))
			ex =         URLError(f"Invalid prefix {prefixText!r} when parsing DOI {_hidePassword(doi)!r}.")
			ex.add_note("A DOI prefix is a directory indicator and a registrant code of digits, separated by '.'.")
			raise ex

		try:
			return cls(matches.group("registrantCode"), suffix, directoryIndicator=matches.group("directoryIndicator"))
		except ValueError as cause:
			raise URLError(f"Invalid suffix {suffix!r} when parsing DOI {doi!r}.") from cause

	def __eq__(self, other: object) -> bool:
		"""
		Compare two DOI names for equality.

		The letters ``A`` to ``Z`` equal their lower-case letters; every other character is compared as it is.

		:param other:      The DOI name to compare with.
		:returns:          ``True``, if both DOI names are equal.
		:raises TypeError: If parameter 'other' is not of type :class:`DOI`.
		"""
		if not isinstance(other, DOI):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: DOI")
			raise ex

		return self._directoryIndicator == other._directoryIndicator and self._registrantCode == other._registrantCode \
			and self._suffix.translate(_ASCII_LOWER) == other._suffix.translate(_ASCII_LOWER)

	def __ne__(self, other: object) -> bool:
		"""
		Compare two DOI names for inequality.

		:param other:      The DOI name to compare with.
		:returns:          ``True``, if both DOI names differ.
		:raises TypeError: If parameter 'other' is not of type :class:`DOI`.
		"""
		if not isinstance(other, DOI):
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: DOI")
			raise ex

		return self._directoryIndicator != other._directoryIndicator or self._registrantCode != other._registrantCode \
			or self._suffix.translate(_ASCII_LOWER) != other._suffix.translate(_ASCII_LOWER)

	def __hash__(self) -> int:
		"""
		Compute the hash of the DOI name, consistent with :meth:`__eq__`.

		:returns: The hash of directory indicator, registrant code and suffix, with the letters ``A`` to ``Z`` in lower
		          case.
		"""
		return hash((self._directoryIndicator, self._registrantCode, self._suffix.translate(_ASCII_LOWER)))

	def __str__(self) -> str:
		"""
		Formats the DOI name as it is written: ``<directory-indicator>.<registrant-code>/<suffix>``.

		:returns: The DOI name.
		"""
		return f"{self._directoryIndicator}.{self._registrantCode}/{self._suffix}"
