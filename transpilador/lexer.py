"""Analisador léxico (lexer) para o subconjunto de Kotlin suportado."""

from __future__ import annotations

import bisect

from .erros import ErroLexico
from .tokens import (
    OPERADORES,
    PALAVRAS_CHAVE,
    ParteExpressao,
    ParteTexto,
    TipoToken,
    Token,
)


class AnalisadorLexico:
    """Converte o código-fonte Kotlin em uma lista de tokens.

    Regras principais:
      * comentários de linha (//) e de bloco (/* ... */, aninhados) são ignorados;
      * strings normais e strings cruas (\"\"\"...\"\"\") produzem um token TEXTO
        com partes literais e partes de expressão (interpolação);
      * posições (linha/coluna) são calculadas a partir do deslocamento no texto.
    """

    def __init__(self, codigo: str) -> None:
        self.codigo = codigo
        self.pos = 0
        self.tamanho = len(codigo)
        self.inicios_linhas = [0]
        for i, c in enumerate(codigo):
            if c == "\n":
                self.inicios_linhas.append(i + 1)
        self.tokens: list[Token] = []

    # ------------------------------------------------------------------ apoio
    def _linha_col(self, pos: int) -> tuple[int, int]:
        indice = bisect.bisect_right(self.inicios_linhas, pos) - 1
        return indice + 1, pos - self.inicios_linhas[indice] + 1

    def _erro(self, mensagem: str, pos: int | None = None) -> ErroLexico:
        pos = self.pos if pos is None else pos
        linha, coluna = self._linha_col(min(pos, self.tamanho))
        return ErroLexico(mensagem, linha, coluna, self.codigo)

    def _atual(self) -> str:
        return self.codigo[self.pos] if self.pos < self.tamanho else ""

    def _espiar(self, deslocamento: int = 1) -> str:
        p = self.pos + deslocamento
        return self.codigo[p] if 0 <= p < self.tamanho else ""

    def _avancar(self, n: int = 1) -> None:
        self.pos += n

    # --------------------------------------------------------------- análise
    def analisar(self) -> list[Token]:
        while self.pos < self.tamanho:
            c = self._atual()

            if c in " \t\r\n\f\v":
                self._avancar()
                continue

            if c == "/" and self._espiar() == "/":
                self._pular_comentario_linha()
                continue

            if c == "/" and self._espiar() == "*":
                self._pular_comentario_bloco()
                continue

            if c.isalpha() or c == "_":
                self._ler_identificador()
                continue

            if c == "`":
                self._ler_identificador_com_crase()
                continue

            if c.isdigit():
                self._ler_numero()
                continue

            if c == '"':
                self._ler_string()
                continue

            if c == "'":
                self._ler_caractere()
                continue

            if self._ler_operador():
                continue

            linha, coluna = self._linha_col(self.pos)
            raise self._erro(f"caractere inesperado {c!r}", self.pos)

        linha, coluna = self._linha_col(self.tamanho)
        self.tokens.append(Token(TipoToken.FIM, "<fim>", linha, coluna))
        return self.tokens

    # ------------------------------------------------------------- comentários
    def _pular_comentario_linha(self) -> None:
        while self.pos < self.tamanho and self._atual() != "\n":
            self._avancar()

    def _pular_comentario_bloco(self) -> None:
        inicio = self.pos
        self._avancar(2)  # /*
        profundidade = 1
        while self.pos < self.tamanho:
            if self._atual() == "/" and self._espiar() == "*":
                profundidade += 1
                self._avancar(2)
            elif self._atual() == "*" and self._espiar() == "/":
                profundidade -= 1
                self._avancar(2)
                if profundidade == 0:
                    return
            else:
                self._avancar()
        raise self._erro("comentário de bloco não encerrado", inicio)

    # ----------------------------------------------------------- identificador
    def _ler_identificador(self) -> None:
        inicio = self.pos
        while self.pos < self.tamanho:
            c = self._atual()
            if c.isalnum() or c == "_":
                self._avancar()
            else:
                break
        valor = self.codigo[inicio : self.pos]
        linha, coluna = self._linha_col(inicio)
        tipo = TipoToken.PALAVRA_CHAVE if valor in PALAVRAS_CHAVE else TipoToken.IDENTIFICADOR
        self.tokens.append(Token(tipo, valor, linha, coluna))

    def _ler_identificador_com_crase(self) -> None:
        inicio = self.pos
        linha, coluna = self._linha_col(inicio)
        self._avancar()  # `
        inicio_nome = self.pos
        while self.pos < self.tamanho and self._atual() != "`":
            if self._atual() == "\n":
                raise self._erro("identificador com crases não pode conter quebra de linha", inicio)
            self._avancar()
        if self.pos >= self.tamanho:
            raise self._erro("identificador com crases não encerrado", inicio)
        nome = self.codigo[inicio_nome : self.pos]
        self._avancar()  # `
        token = Token(TipoToken.IDENTIFICADOR, nome, linha, coluna)
        token.extra["crase"] = True
        self.tokens.append(token)

    # ---------------------------------------------------------------- números
    def _ler_numero(self) -> None:
        inicio = self.pos
        linha, coluna = self._linha_col(inicio)
        base = 10
        tem_ponto = False
        tem_expoente = False
        sufixo = ""

        if self._atual() == "0" and self._espiar() and self._espiar() in "xX":
            base = 16
            self._avancar(2)
            while self.pos < self.tamanho and (
                self._atual().isdigit()
                or self._atual().lower() in "abcdef"
                or self._atual() == "_"
            ):
                self._avancar()
        elif self._atual() == "0" and self._espiar() and self._espiar() in "bB":
            base = 2
            self._avancar(2)
            while self.pos < self.tamanho and self._atual() in "01_":
                self._avancar()
        else:
            while self.pos < self.tamanho and (self._atual().isdigit() or self._atual() == "_"):
                self._avancar()

            # Ponto decimal: não confundir com o operador de intervalo (..).
            if (
                self._atual() == "."
                and self._espiar().isdigit()
                and self._espiar(2) != "."
            ):
                tem_ponto = True
                self._avancar()
                while self.pos < self.tamanho and (self._atual().isdigit() or self._atual() == "_"):
                    self._avancar()

            if self._atual() and self._atual() in "eE":
                tem_expoente = True
                self._avancar()
                if self._atual() and self._atual() in "+-":
                    self._avancar()
                if not self._atual().isdigit():
                    raise self._erro("expoente numérico malformado", inicio)
                while self.pos < self.tamanho and (self._atual().isdigit() or self._atual() == "_"):
                    self._avancar()

        if self._atual() and self._atual() in "fF":
            sufixo = self._atual()
            self._avancar()
        elif self._atual() and self._atual() in "lL":
            sufixo = self._atual()
            self._avancar()
        elif self._atual() and self._atual() in "uU":
            sufixo = self._atual()
            self._avancar()
            if self._atual() and self._atual() in "lL":
                sufixo += self._atual()
                self._avancar()

        bruto = self.codigo[inicio : self.pos]
        limpo = bruto.replace("_", "")
        if sufixo:
            limpo = limpo[: len(limpo) - len(sufixo)]

        try:
            if tem_ponto or tem_expoente:
                numero: int | float = float(limpo)
            else:
                numero = int(limpo, base)
        except ValueError:
            raise self._erro(f"literal numérico inválido: {bruto}", inicio) from None

        if tem_ponto or tem_expoente or sufixo in ("f", "F"):
            tipo = TipoToken.FLUTUANTE if sufixo in ("f", "F") else TipoToken.REAL
        elif sufixo in ("l", "L", "uL", "UL", "ul", "Ul", "Ul", "uL"):
            tipo = TipoToken.LONGO
        elif isinstance(numero, int) and not (-(2**31) <= numero <= 2**31 - 1):
            tipo = TipoToken.LONGO
        else:
            tipo = TipoToken.INTEIRO

        token = Token(tipo, bruto, linha, coluna, numero=numero, bruto=bruto)
        token.extra["base"] = base
        token.extra["sufixo"] = sufixo
        self.tokens.append(token)

    # ---------------------------------------------------------------- strings
    def _ler_string(self) -> None:
        inicio = self.pos
        linha, coluna = self._linha_col(inicio)
        tripla = self.codigo.startswith('"""', self.pos)

        if tripla:
            self._avancar(3)
            partes, bruto = self._ler_conteudo_string(tripla=True, inicio=inicio)
            if not self.codigo.startswith('"""', self.pos):
                raise self._erro("string crua não encerrada", inicio)
            self._avancar(3)
        else:
            self._avancar(1)
            partes, bruto = self._ler_conteudo_string(tripla=False, inicio=inicio)
            if self._atual() != '"':
                raise self._erro("string não encerrada", inicio)
            self._avancar(1)

        token = Token(TipoToken.TEXTO, bruto, linha, coluna, partes=partes, bruto=bruto)
        token.extra["tripla"] = tripla
        self.tokens.append(token)

    def _ler_conteudo_string(self, tripla: bool, inicio: int) -> tuple[list, str]:
        partes: list[ParteTexto | ParteExpressao] = []
        buffer: list[str] = []

        def descarregar() -> None:
            if buffer:
                partes.append(ParteTexto("".join(buffer)))
                buffer.clear()

        while self.pos < self.tamanho:
            if tripla:
                if self.codigo.startswith('"""', self.pos):
                    break
                c = self._atual()
                if c == "$":
                    descarregar()
                    self._ler_template(partes)
                    continue
                buffer.append(c)
                self._avancar()
                continue

            c = self._atual()
            if c == '"':
                break
            if c == "\\":
                buffer.append(self._ler_escape())
                continue
            if c == "$":
                descarregar()
                self._ler_template(partes)
                continue
            if c == "\n":
                raise self._erro("quebra de linha em string comum (use string crua com \"\"\")", inicio)
            buffer.append(c)
            self._avancar()

        descarregar()
        bruto = self.codigo[inicio : self.pos]
        return partes, bruto

    def _ler_escape(self) -> str:
        marca = self.pos
        self._avancar()  # barra invertida
        if self.pos >= self.tamanho:
            raise self._erro("sequência de escape incompleta", marca)
        c = self._atual()
        self._avancar()
        simples = {
            "n": "\n",
            "r": "\r",
            "t": "\t",
            "b": "\b",
            "f": "\f",
            "\\": "\\",
            '"': '"',
            "'": "'",
            "$": "$",
            "0": "\0",
        }
        if c in simples:
            return simples[c]
        if c == "u":
            digitos = self.codigo[self.pos : self.pos + 4]
            if len(digitos) != 4 or any(d not in "0123456789abcdefABCDEF" for d in digitos):
                raise self._erro("escape unicode inválido; esperado \\uXXXX", marca)
            self._avancar(4)
            return chr(int(digitos, 16))
        # Escape desconhecido: mantém o caractere literal (tolera códigos Kotlin
        # que usam escapes não previstos na implementação).
        return c

    def _ler_template(self, partes: list) -> None:
        marca = self.pos
        self._avancar()  # $
        c = self._atual()

        if c == "{":
            linha, coluna = self._linha_col(self.pos + 1)
            codigo = self._ler_expressao_interpolada(marca)
            partes.append(ParteExpressao(codigo, linha, coluna))
            return

        if c.isalpha() or c == "_":
            inicio = self.pos
            while self.pos < self.tamanho and (self._atual().isalnum() or self._atual() == "_"):
                self._avancar()
            codigo = self.codigo[inicio : self.pos]
            linha, coluna = self._linha_col(inicio)
            partes.append(ParteExpressao(codigo, linha, coluna))
            return

        # '$' sem identificador ou chave: trata como texto literal.
        partes.append(ParteTexto("$"))

    def _ler_expressao_interpolada(self, marca: int) -> str:
        # pos está em '{'
        linha, coluna = self._linha_col(self.pos)
        self._avancar()  # {
        inicio_codigo = self.pos
        profundidade = 1
        while self.pos < self.tamanho:
            c = self._atual()
            if c == '"':
                self._pular_string_literal()
                continue
            if c == "'":
                self._pular_caractere_literal()
                continue
            if c == "/" and self._espiar() == "/":
                self._pular_comentario_linha()
                continue
            if c == "/" and self._espiar() == "*":
                self._pular_comentario_bloco()
                continue
            if c == "{":
                profundidade += 1
                self._avancar()
                continue
            if c == "}":
                profundidade -= 1
                if profundidade == 0:
                    codigo = self.codigo[inicio_codigo : self.pos]
                    self._avancar()  # }
                    return codigo
                self._avancar()
                continue
            self._avancar()
        raise self._erro("interpolação '${' não encerrada", marca)

    def _pular_string_literal(self) -> None:
        inicio = self.pos
        tripla = self.codigo.startswith('"""', self.pos)
        if tripla:
            self._avancar(3)
            fim = self.codigo.find('"""', self.pos)
            if fim == -1:
                raise self._erro("string crua não encerrada", inicio)
            self.pos = fim + 3
            return
        self._avancar()
        while self.pos < self.tamanho:
            c = self._atual()
            if c == "\\":
                self._avancar(2)
                continue
            if c == '"':
                self._avancar()
                return
            if c == "\n":
                raise self._erro("string não encerrada", inicio)
            self._avancar()
        raise self._erro("string não encerrada", inicio)

    def _pular_caractere_literal(self) -> None:
        inicio = self.pos
        self._avancar()
        while self.pos < self.tamanho:
            c = self._atual()
            if c == "\\":
                self._avancar(2)
                continue
            if c == "'":
                self._avancar()
                return
            if c == "\n":
                raise self._erro("caractere literal não encerrado", inicio)
            self._avancar()
        raise self._erro("caractere literal não encerrado", inicio)

    # ------------------------------------------------------------- caracteres
    def _ler_caractere(self) -> None:
        inicio = self.pos
        linha, coluna = self._linha_col(inicio)
        self._avancar()  # '
        if self.pos >= self.tamanho:
            raise self._erro("caractere literal não encerrado", inicio)
        if self._atual() == "\\":
            valor = self._ler_escape()
        else:
            if self._atual() == "\n":
                raise self._erro("caractere literal não encerrado", inicio)
            valor = self._atual()
            self._avancar()
        if self._atual() != "'":
            raise self._erro("caractere literal deve conter exatamente um caractere", inicio)
        self._avancar()
        bruto = self.codigo[inicio : self.pos]
        self.tokens.append(
            Token(TipoToken.CARACTERE, valor, linha, coluna, bruto=bruto)
        )

    # -------------------------------------------------------------- operadores
    def _ler_operador(self) -> bool:
        for op in OPERADORES:
            if self.codigo.startswith(op, self.pos):
                linha, coluna = self._linha_col(self.pos)
                self.tokens.append(Token(TipoToken.OPERADOR, op, linha, coluna))
                self._avancar(len(op))
                return True
        return False
