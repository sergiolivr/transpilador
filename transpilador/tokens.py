"""Definição dos tokens da linguagem de origem (Kotlin) e palavras reservadas."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class TipoToken(Enum):
    PALAVRA_CHAVE = "palavra-chave"
    IDENTIFICADOR = "identificador"
    INTEIRO = "literal inteiro"
    LONGO = "literal longo"
    FLUTUANTE = "literal flutuante"
    REAL = "literal real"
    CARACTERE = "literal caractere"
    TEXTO = "literal texto"
    OPERADOR = "operador/símbolo"
    FIM = "fim do arquivo"


# Palavras-chave rígidas de Kotlin. As palavras contextuais (soft keywords)
# são reconhecidas pelo analisador sintático como identificadores.
PALAVRAS_CHAVE = {
    "as",
    "break",
    "class",
    "continue",
    "do",
    "else",
    "false",
    "for",
    "fun",
    "if",
    "in",
    "interface",
    "is",
    "null",
    "object",
    "package",
    "return",
    "super",
    "this",
    "throw",
    "true",
    "try",
    "typealias",
    "typeof",
    "val",
    "var",
    "when",
    "while",
}

# Palavras contextuais usadas na gramática implementada. Não são reservadas
# pela linguagem, mas o analisador as trata em posições específicas.
PALAVRAS_CONTEXTUAIS = {
    "abstract",
    "annotation",
    "by",
    "catch",
    "companion",
    "const",
    "constructor",
    "crossinline",
    "data",
    "delegate",
    "dynamic",
    "enum",
    "expect",
    "external",
    "field",
    "file",
    "final",
    "finally",
    "get",
    "import",
    "infix",
    "init",
    "inline",
    "inner",
    "internal",
    "lateinit",
    "noinline",
    "open",
    "operator",
    "out",
    "override",
    "param",
    "private",
    "property",
    "protected",
    "public",
    "receiver",
    "reified",
    "sealed",
    "set",
    "setparam",
    "suspend",
    "tailrec",
    "vararg",
    "where",
}

# Operadores e símbolos, do mais longo para o mais curto (casamento maximal).
OPERADORES = [
    "!==",
    "===",
    "..<",
    "?.",
    "?:",
    "!!",
    "->",
    "=>",
    "::",
    "&&",
    "||",
    "==",
    "!=",
    "<=",
    ">=",
    "+=",
    "-=",
    "*=",
    "/=",
    "%=",
    "++",
    "--",
    "..",
    "+",
    "-",
    "*",
    "/",
    "%",
    "=",
    "<",
    ">",
    "!",
    "?",
    ":",
    ".",
    ",",
    ";",
    "(",
    ")",
    "[",
    "]",
    "{",
    "}",
    "@",
    "&",
    "|",
    "^",
    "~",
]


@dataclass
class ParteTexto:
    """Trecho literal de uma string."""

    texto: str


@dataclass
class ParteExpressao:
    """Trecho `${...}` de uma string, guardado como código-fonte a analisar."""

    codigo: str
    linha: int
    coluna: int


@dataclass
class Token:
    tipo: TipoToken
    valor: str
    linha: int
    coluna: int
    partes: list[ParteTexto | ParteExpressao] | None = None
    numero: int | float | None = None
    bruto: str | None = None
    extra: dict = field(default_factory=dict)

    def __str__(self) -> str:
        if self.tipo is TipoToken.TEXTO:
            return f"{self.tipo.value} {self.bruto!r}"
        return f"{self.tipo.value} {self.valor!r}"

    def eh(self, valor: str) -> bool:
        return self.valor == valor

    def eh_tipo(self, tipo: TipoToken) -> bool:
        return self.tipo is tipo
