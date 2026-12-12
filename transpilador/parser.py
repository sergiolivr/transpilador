"""Analisador sintático descendente recursivo para o subconjunto de Kotlin."""

from __future__ import annotations

from .ast_no import (
    AcessoMembro,
    AliasTipo,
    Argumento,
    Atribuicao,
    Binario,
    Bloco,
    BlocoInit,
    Captura,
    Chamada,
    ComandoRotulado,
    ComandoVazio,
    CondicaoQuando,
    ConstrutorSecundario,
    Continue,
    ConversaoAs,
    DeclaracaoClasse,
    DeclaracaoDesestruturacao,
    DeclaracaoFuncao,
    DeclaracaoVariavel,
    Elvis,
    EntradaEnum,
    EntradaQuando,
    Enquanto,
    Este,
    ExpressaoComando,
    FacaEnquanto,
    Identificador,
    Importacao,
    Indexacao,
    Infixo,
    Lambda,
    Lance,
    Literal,
    NaoNulo,
    No,
    Para,
    Parametro,
    ParametroGenerico,
    Programa,
    Quando,
    Quebre,
    ReferenciaClasse,
    Retorne,
    Se,
    Super,
    SuperTipo,
    Tente,
    TextoInterpolado,
    TipoNo,
    Unario,
)
from .erros import ErroSintatico
from .lexer import AnalisadorLexico
from .tokens import PALAVRAS_CONTEXTUAIS, ParteExpressao, ParteTexto, TipoToken, Token

MODIFICADORES = {
    "abstract",
    "annotation",
    "companion",
    "const",
    "crossinline",
    "data",
    "enum",
    "expect",
    "external",
    "final",
    "infix",
    "inline",
    "inner",
    "internal",
    "lateinit",
    "noinline",
    "open",
    "operator",
    "out",
    "override",
    "private",
    "protected",
    "public",
    "reified",
    "sealed",
    "suspend",
    "tailrec",
    "vararg",
    "actual",
}

OPERADORES_ATRIBUICAO = {"=", "+=", "-=", "*=", "/=", "%="}
OPERADORES_INFIXOS = {"to", "until", "downTo", "step"}

INICIO_EXPRESSAO_TIPOS = {
    TipoToken.INTEIRO,
    TipoToken.LONGO,
    TipoToken.FLUTUANTE,
    TipoToken.REAL,
    TipoToken.CARACTERE,
    TipoToken.TEXTO,
    TipoToken.IDENTIFICADOR,
}


class AnalisadorSintatico:
    def __init__(self, tokens: list[Token], codigo: str) -> None:
        self.tokens = tokens
        self.codigo = codigo
        self.pos = 0
        self._corpo_quando_simples = False

    # --------------------------------------------------------------- utilidades
    def _atual(self) -> Token:
        return self.tokens[self.pos]

    def _espiar(self, n: int = 1) -> Token:
        p = min(self.pos + n, len(self.tokens) - 1)
        return self.tokens[p]

    def _avancar(self) -> Token:
        token = self._atual()
        if token.tipo is not TipoToken.FIM:
            self.pos += 1
        return token

    def _verificar(self, valor: str) -> bool:
        token = self._atual()
        if token.tipo in {
            TipoToken.OPERADOR,
            TipoToken.PALAVRA_CHAVE,
            TipoToken.IDENTIFICADOR,
        }:
            return token.valor == valor
        return False

    def _verificar_tipo(self, tipo: TipoToken) -> bool:
        return self._atual().tipo is tipo

    def _eh_operador(self, *valores: str) -> bool:
        token = self._atual()
        return token.tipo is TipoToken.OPERADOR and token.valor in valores

    def _aceitar(self, valor: str) -> Token | None:
        if self._verificar(valor):
            return self._avancar()
        return None

    def _aceitar_tipo(self, tipo: TipoToken) -> Token | None:
        if self._verificar_tipo(tipo):
            return self._avancar()
        return None

    def _esperar(self, valor: str, mensagem: str | None = None) -> Token:
        if self._verificar(valor):
            return self._avancar()
        atual = self._atual()
        raise ErroSintatico(
            mensagem or f"esperado {valor!r}, encontrado {atual.valor!r}",
            atual.linha,
            atual.coluna,
            self.codigo,
        )

    def _esperar_identificador(self, mensagem: str = "esperado um identificador") -> Token:
        if self._verificar_tipo(TipoToken.IDENTIFICADOR):
            return self._avancar()
        atual = self._atual()
        raise ErroSintatico(
            f"{mensagem}; encontrado {atual.valor!r}",
            atual.linha,
            atual.coluna,
            self.codigo,
        )

    def _erro(self, mensagem: str, token: Token | None = None) -> ErroSintatico:
        token = token or self._atual()
        return ErroSintatico(mensagem, token.linha, token.coluna, self.codigo)

    def _pular_ponto_e_virgula(self) -> None:
        while self._aceitar(";"):
            pass

    def _posicionar(self, no: No, token: Token) -> No:
        return no.posicionar(token.linha, token.coluna)

    def _token_em_nova_linha(self) -> bool:
        if self.pos == 0:
            return False
        anterior = self.tokens[self.pos - 1]
        return self._atual().linha > anterior.linha

    # ----------------------------------------------------------------- entrada
    def analisar(self) -> Programa:
        declaracoes: list[No] = []
        pacote: str | None = None
        importacoes: list[Importacao] = []

        while not self._verificar_tipo(TipoToken.FIM):
            if self._aceitar(";"):
                continue
            if self._verificar("package"):
                pacote = self._analisar_pacote()
                continue
            if self._verificar("import"):
                importacoes.append(self._analisar_importacao())
                continue
            if self._verificar("@"):
                self._pular_anotacao()
                continue

            mods = self._analisar_modificadores()
            declaracao = self._analisar_declaracao(mods, topo=True)
            if declaracao is not None:
                declaracoes.append(declaracao)

        programa = Programa(declaracoes, pacote, importacoes)
        programa.codigo_fonte = self.codigo
        return programa

    def _analisar_pacote(self) -> str:
        self._esperar("package")
        nome = self._nome_qualificado()
        self._pular_ponto_e_virgula()
        return nome

    def _analisar_importacao(self) -> Importacao:
        token = self._esperar("import")
        partes = [self._esperar_identificador("esperado nome no import").valor]
        while self._aceitar("."):
            if self._aceitar("*"):
                partes.append("*")
                break
            partes.append(self._esperar_identificador("esperado identificador no import").valor)
        alias = None
        if self._verificar("as"):
            self._avancar()
            alias = self._esperar_identificador("esperado alias no import").valor
        self._pular_ponto_e_virgula()
        return Importacao(".".join(partes), alias).posicionar(token.linha, token.coluna)

    def _nome_qualificado(self) -> str:
        partes = [self._esperar_identificador().valor]
        while self._verificar(".") and self._espiar().tipo is TipoToken.IDENTIFICADOR:
            self._avancar()
            partes.append(self._esperar_identificador().valor)
        return ".".join(partes)

    # -------------------------------------------------------------- anotações
    def _pular_anotacao(self) -> None:
        self._esperar("@")
        # alvo de uso, por exemplo @get: ou @file:
        if self._verificar_tipo(TipoToken.IDENTIFICADOR) and self._espiar().valor == ":":
            self._avancar()
            self._avancar()
        # nome qualificado
        self._esperar_identificador("esperado nome da anotação")
        while self._aceitar("."):
            self._esperar_identificador("esperado nome da anotação")
        if self._verificar("("):
            self._pular_parenteses()

    def _pular_parenteses(self) -> None:
        self._esperar("(")
        profundidade = 1
        while profundidade > 0 and not self._verificar_tipo(TipoToken.FIM):
            if self._verificar("("):
                profundidade += 1
            elif self._verificar(")"):
                profundidade -= 1
            self._avancar()
        if profundidade != 0:
            raise self._erro("parênteses de anotação não encerrados")

    # ------------------------------------------------------------ modificadores
    def _analisar_modificadores(self) -> list[str]:
        mods: list[str] = []
        while True:
            if self._verificar("@"):
                self._pular_anotacao()
                continue
            token = self._atual()
            if token.tipo is TipoToken.IDENTIFICADOR and token.valor in MODIFICADORES:
                # "companion" só é modificador quando seguido de "object".
                if token.valor == "companion" and self._espiar().valor != "object":
                    break
                mods.append(token.valor)
                self._avancar()
                continue
            break
        return mods

    # --------------------------------------------------------------- declarações
    def _analisar_declaracao(self, mods: list[str], topo: bool = False) -> No | None:
        if self._verificar("fun"):
            if self._espiar().valor == "interface":
                self._avancar()  # fun
                return self._analisar_classe(mods, eh_interface=True, eh_fun_interface=True)
            return self._analisar_funcao(mods)

        if self._verificar("val") or self._verificar("var"):
            return self._analisar_propriedade(mods)

        if self._verificar("class"):
            return self._analisar_classe(mods)

        if self._verificar("interface"):
            return self._analisar_classe(mods, eh_interface=True)

        if self._verificar("object"):
            return self._analisar_objeto(mods)

        if self._verificar("typealias"):
            return self._analisar_alias()

        if self._verificar("constructor"):
            return self._analisar_construtor_secundario()

        if self._verificar("init"):
            return self._analisar_init()

        atual = self._atual()
        raise self._erro(f"declaração inesperada: {atual.valor!r}", atual)

    def _analisar_funcao(self, mods: list[str]) -> DeclaracaoFuncao:
        token = self._esperar("fun")
        genericos = self._analisar_genericos() if self._verificar("<") else []

        tipo_recebedor: TipoNo | None = None
        # Tenta reconhecer sintaxe de extensão: fun Tipo.nome(...)
        if self._verificar_tipo(TipoToken.IDENTIFICADOR) or self._verificar("("):
            salvo = self.pos
            try:
                candidato = self._analisar_tipo_simples()
                if self._verificar(".") and self._espiar().tipo is TipoToken.IDENTIFICADOR:
                    self._avancar()
                    tipo_recebedor = candidato
                else:
                    self.pos = salvo
            except ErroSintatico:
                self.pos = salvo

        nome_token = self._esperar_identificador("esperado nome da função")
        self._esperar("(", "esperado '(' na declaração da função")
        parametros = self._analisar_parametros(")")
        self._esperar(")")

        tipo_retorno = None
        if self._aceitar(":"):
            tipo_retorno = self._analisar_tipo()

        corpo: Bloco | None = None
        expressao_corpo: No | None = None
        if self._aceitar("="):
            expressao_corpo = self._analisar_expressao()
        elif self._verificar("{"):
            corpo = self._analisar_bloco()
        else:
            # método abstrato/de interface; sem corpo
            pass

        return self._posicionar(
            DeclaracaoFuncao(
                nome_token.valor,
                parametros,
                tipo_retorno,
                corpo,
                expressao_corpo,
                mods,
                genericos,
                tipo_recebedor,
            ),
            token,
        )

    def _analisar_parametros(self, terminador: str) -> list[Parametro]:
        parametros: list[Parametro] = []
        if self._verificar(terminador):
            return parametros

        while True:
            token = self._atual()
            mods: list[str] = []
            while (
                self._atual().tipo is TipoToken.IDENTIFICADOR
                and self._atual().valor in MODIFICADORES | {"val", "var"}
            ):
                mods.append(self._atual().valor)
                self._avancar()
            # "val"/"var" são palavras-chave, não identificadores
            while self._verificar("val") or self._verificar("var"):
                mods.append(self._atual().valor)
                self._avancar()

            nome = self._esperar_identificador("esperado nome do parâmetro")
            tipo = None
            if self._aceitar(":"):
                tipo = self._analisar_tipo()
            padrao = None
            if self._aceitar("="):
                padrao = self._analisar_expressao()
            parametros.append(
                self._posicionar(
                    Parametro(nome.valor, tipo, padrao, "vararg" in mods, mods),
                    token,
                )
            )
            if not self._aceitar(","):
                break
            if self._verificar(terminador):
                break
        return parametros

    def _analisar_genericos(self) -> list[ParametroGenerico]:
        self._esperar("<")
        parametros: list[ParametroGenerico] = []
        while not self._verificar(">"):
            token = self._atual()
            variancia = None
            if self._verificar("in") or self._verificar("out"):
                variancia = self._avancar().valor
            if self._verificar("reified"):
                self._avancar()
            nome = self._esperar_identificador("esperado parâmetro genérico")
            limite = None
            if self._aceitar(":"):
                limite = self._analisar_tipo()
            parametros.append(
                self._posicionar(ParametroGenerico(nome.valor, limite, variancia), token)
            )
            if not self._aceitar(","):
                break
        self._esperar(">")
        return parametros

    def _analisar_propriedade(self, mods: list[str]) -> No:
        token = self._atual()
        mutavel = self._atual().valor == "var"
        self._avancar()  # val/var

        if self._verificar("("):
            return self._analisar_desestruturacao(token, mutavel)

        tipo_recebedor: TipoNo | None = None
        if self._verificar_tipo(TipoToken.IDENTIFICADOR):
            salvo = self.pos
            try:
                candidato = self._analisar_tipo_simples()
                if self._verificar(".") and self._espiar().tipo is TipoToken.IDENTIFICADOR:
                    self._avancar()
                    tipo_recebedor = candidato
                else:
                    self.pos = salvo
            except ErroSintatico:
                self.pos = salvo

        nome = self._esperar_identificador("esperado nome da propriedade")
        tipo = None
        if self._aceitar(":"):
            tipo = self._analisar_tipo()

        inicializador = None
        delegado = None
        if self._aceitar("="):
            inicializador = self._analisar_expressao()
        elif self._verificar("by"):
            self._avancar()
            delegado = self._analisar_expressao()

        getter = None
        setter = None

        # Acessores: get/set, possivelmente precedidos de visibilidade.
        while True:
            salvo = self.pos
            acessor_mods: list[str] = []
            while (
                self._atual().tipo is TipoToken.IDENTIFICADOR
                and self._atual().valor in {"private", "protected", "public", "internal"}
            ):
                acessor_mods.append(self._avancar().valor)
            if self._verificar("get"):
                self._avancar()
                if self._verificar("("):
                    self._pular_parenteses()
                if self._aceitar("="):
                    getter = self._analisar_expressao()
                elif self._verificar("{"):
                    bloco = self._analisar_bloco()
                    getter = bloco
                continue
            if self._verificar("set"):
                self._avancar()
                if self._verificar("("):
                    self._pular_parenteses()
                if self._aceitar("="):
                    setter = self._analisar_expressao()
                elif self._verificar("{"):
                    setter = self._analisar_bloco()
                # "private set" sem corpo: apenas restringe visibilidade
                continue
            self.pos = salvo
            break

        self._pular_ponto_e_virgula()
        declaracao = DeclaracaoVariavel(
            nome.valor,
            tipo,
            inicializador,
            mutavel,
            mods,
            delegado,
            getter,
            setter,
        )
        declaracao.tipo_recebedor = tipo_recebedor
        return self._posicionar(declaracao, token)

    def _analisar_desestruturacao(self, token: Token, mutavel: bool) -> DeclaracaoDesestruturacao:
        self._esperar("(")
        nomes: list[str] = []
        tipos: list[TipoNo | None] = []
        while not self._verificar(")"):
            nome = self._esperar_identificador("esperado nome na desestruturação")
            tipo = None
            if self._aceitar(":"):
                tipo = self._analisar_tipo()
            nomes.append(nome.valor)
            tipos.append(tipo)
            if not self._aceitar(","):
                break
        self._esperar(")")
        self._esperar("=", "esperado '=' na declaração desestruturada")
        inicializador = self._analisar_expressao()
        self._pular_ponto_e_virgula()
        return self._posicionar(
            DeclaracaoDesestruturacao(nomes, tipos, inicializador, mutavel), token
        )

    def _analisar_classe(
        self,
        mods: list[str],
        eh_interface: bool = False,
        eh_fun_interface: bool = False,
    ) -> DeclaracaoClasse:
        token = self._atual()
        if eh_interface:
            self._esperar("interface")
        else:
            self._esperar("class")

        nome = self._esperar_identificador("esperado nome da classe")
        genericos = self._analisar_genericos() if self._verificar("<") else []

        parametros: list[Parametro] = []
        if not eh_interface and self._verificar("("):
            self._avancar()
            parametros = self._analisar_parametros(")")
            self._esperar(")")

        supertipos: list[SuperTipo] = []
        if self._aceitar(":"):
            supertipos = self._analisar_supertipos()

        if self._verificar("where"):
            self._pular_where()

        membros: list[No] = []
        entradas_enum: list[EntradaEnum] = []
        if self._verificar("{"):
            membros, entradas_enum = self._analisar_corpo_classe("enum" in mods)

        classe = DeclaracaoClasse(
            nome.valor,
            parametros,
            supertipos,
            membros,
            genericos,
            mods,
            eh_interface=eh_interface,
            eh_data="data" in mods,
            eh_enum="enum" in mods,
            eh_sealed="sealed" in mods,
            eh_fun_interface=eh_fun_interface,
            entradas_enum=entradas_enum,
        )
        return self._posicionar(classe, token)

    def _analisar_supertipos(self) -> list[SuperTipo]:
        supertipos: list[SuperTipo] = []
        while True:
            token = self._atual()
            tipo = self._analisar_tipo()
            argumentos = None
            if self._verificar("("):
                self._avancar()
                argumentos = self._analisar_argumentos()
                self._esperar(")")
            supertipo = self._posicionar(SuperTipo(tipo, argumentos), token)
            if self._verificar("by"):
                self._avancar()
                supertipo.delegado = self._analisar_expressao()  # não suportado no código gerado
            supertipos.append(supertipo)
            if not self._aceitar(","):
                break
        return supertipos

    def _pular_where(self) -> None:
        self._esperar("where")
        # Consome restrições T : Tipo separadas por vírgula até '{' ou ';'.
        profundidade = 0
        while not self._verificar_tipo(TipoToken.FIM):
            if self._verificar("{"):
                break
            if self._verificar("<"):
                profundidade += 1
            elif self._verificar(">"):
                profundidade -= 1
            elif self._verificar(";") and profundidade == 0:
                self._avancar()
                break
            self._avancar()

    def _analisar_corpo_classe(self, eh_enum: bool) -> tuple[list[No], list[EntradaEnum]]:
        self._esperar("{")
        membros: list[No] = []
        entradas: list[EntradaEnum] = []

        if eh_enum:
            while not self._verificar("}") and not self._verificar(";") and not self._verificar_tipo(TipoToken.FIM):
                if self._verificar("@"):
                    self._pular_anotacao()
                    continue
                token = self._atual()
                nome = self._esperar_identificador("esperado nome da entrada do enum")
                argumentos: list[No] = []
                if self._verificar("("):
                    self._avancar()
                    argumentos = self._analisar_argumentos()
                    self._esperar(")")
                if self._verificar("{"):
                    # corpo próprio da entrada; não suportado, mas consumido
                    self._analisar_bloco()
                entradas.append(
                    self._posicionar(EntradaEnum(nome.valor, argumentos), token)
                )
                if not self._aceitar(","):
                    break
            self._aceitar(";")

        while not self._verificar("}") and not self._verificar_tipo(TipoToken.FIM):
            if self._aceitar(";"):
                continue
            mods = self._analisar_modificadores()
            atual = self._atual()
            if self._verificar("init"):
                membros.append(self._analisar_init())
            elif self._verificar("constructor"):
                membros.append(self._analisar_construtor_secundario())
            elif self._verificar("fun"):
                if self._espiar().valor == "interface":
                    self._avancar()
                    membros.append(
                        self._analisar_classe(mods, eh_interface=True, eh_fun_interface=True)
                    )
                else:
                    membros.append(self._analisar_funcao(mods))
            elif self._verificar("val") or self._verificar("var"):
                membros.append(self._analisar_propriedade(mods))
            elif self._verificar("class"):
                membros.append(self._analisar_classe(mods))
            elif self._verificar("interface"):
                membros.append(self._analisar_classe(mods, eh_interface=True))
            elif self._verificar("object"):
                membros.append(self._analisar_objeto(mods))
            else:
                raise self._erro(f"membro de classe inesperado: {atual.valor!r}", atual)

        self._esperar("}")
        return membros, entradas

    def _analisar_objeto(self, mods: list[str]) -> DeclaracaoClasse:
        token = self._esperar("object")
        if self._verificar_tipo(TipoToken.IDENTIFICADOR):
            nome_token = self._avancar()
        elif "companion" in mods or self._verificar("{") or self._verificar(":"):
            nome_token = Token(TipoToken.IDENTIFICADOR, "Companion", token.linha, token.coluna)
        else:
            nome_token = self._esperar_identificador("esperado nome do objeto")
        supertipos: list[SuperTipo] = []
        if self._aceitar(":"):
            supertipos = self._analisar_supertipos()
        membros: list[No] = []
        entradas: list[EntradaEnum] = []
        if self._verificar("{"):
            membros, entradas = self._analisar_corpo_classe(False)
        return self._posicionar(
            DeclaracaoClasse(
                nome_token.valor,
                [],
                supertipos,
                membros,
                [],
                mods,
                eh_objeto=True,
                eh_companion="companion" in mods,
            ),
            token,
        )

    def _analisar_construtor_secundario(self) -> ConstrutorSecundario:
        token = self._esperar("constructor")
        self._esperar("(")
        parametros = self._analisar_parametros(")")
        self._esperar(")")
        delegacao = None
        if self._aceitar(":"):
            if self._verificar("this") or self._verificar("super"):
                nome = self._avancar().valor
                self._esperar("(")
                argumentos = self._analisar_argumentos()
                self._esperar(")")
                delegacao = Chamada(
                    Identificador(nome).posicionar(token.linha, token.coluna), argumentos
                ).posicionar(token.linha, token.coluna)
            else:
                raise self._erro("esperado 'this(...)' ou 'super(...)' na delegação do construtor")
        corpo = self._analisar_bloco() if self._verificar("{") else Bloco([])
        return self._posicionar(ConstrutorSecundario(parametros, delegacao, corpo), token)

    def _analisar_init(self) -> BlocoInit:
        token = self._esperar("init")
        return self._posicionar(BlocoInit(self._analisar_bloco()), token)

    def _analisar_alias(self) -> AliasTipo:
        token = self._esperar("typealias")
        nome = self._esperar_identificador("esperado nome do typealias")
        if self._verificar("<"):
            self._analisar_genericos()
        self._esperar("=", "esperado '=' no typealias")
        tipo = self._analisar_tipo()
        self._pular_ponto_e_virgula()
        return self._posicionar(AliasTipo(nome.valor, tipo), token)

    # ------------------------------------------------------------------ tipos
    def _analisar_tipo_simples(self) -> TipoNo:
        """Tipo sem nome qualificado, usado para detectar receptor de extensão."""
        token = self._atual()
        nome = self._esperar_identificador("esperado tipo do receptor")
        argumentos: list[TipoNo] = []
        if self._verificar("<"):
            self._avancar()
            while not self._verificar(">"):
                variancia = None
                if self._verificar("in") or self._verificar("out"):
                    variancia = self._avancar().valor
                if self._verificar("*"):
                    self._avancar()
                    argumentos.append(TipoNo("*", variancia="*").posicionar(token.linha, token.coluna))
                else:
                    arg = self._analisar_tipo()
                    arg.variancia = variancia
                    argumentos.append(arg)
                if not self._aceitar(","):
                    break
            self._esperar(">")
        anulavel = bool(self._aceitar("?"))
        return self._posicionar(TipoNo(nome.valor, argumentos, anulavel), token)

    def _analisar_tipo(self) -> TipoNo:
        token = self._atual()

        if self._verificar("("):
            salvo = self.pos
            self._avancar()
            parametros: list[TipoNo] = []
            nomes: list[str | None] = []
            if not self._verificar(")"):
                while True:
                    nome = None
                    if (
                        self._verificar_tipo(TipoToken.IDENTIFICADOR)
                        and self._espiar().valor == ":"
                    ):
                        nome = self._avancar().valor
                        self._avancar()
                    parametros.append(self._analisar_tipo())
                    nomes.append(nome)
                    if not self._aceitar(","):
                        break
            self._esperar(")")
            if self._aceitar("->"):
                retorno = self._analisar_tipo()
                tipo = TipoNo(
                    "Function",
                    eh_funcao=True,
                    parametros_funcao=parametros,
                    nomes_parametros_funcao=nomes,
                    retorno_funcao=retorno,
                )
                if self._aceitar("?"):
                    tipo.anulavel = True
                return self._posicionar(tipo, token)
            raise self._erro("tipo entre parênteses deve ser um tipo de função '(A, B) -> C'")

        nome_partes = [self._esperar_identificador("esperado tipo").valor]
        while self._verificar(".") and self._espiar().tipo is TipoToken.IDENTIFICADOR:
            self._avancar()
            nome_partes.append(self._esperar_identificador("esperado tipo").valor)

        argumentos: list[TipoNo] = []
        if self._verificar("<"):
            self._avancar()
            while not self._verificar(">"):
                variancia = None
                if self._verificar("in") or self._verificar("out"):
                    variancia = self._avancar().valor
                if self._verificar("*"):
                    self._avancar()
                    argumentos.append(TipoNo("*", variancia="*").posicionar(token.linha, token.coluna))
                else:
                    arg = self._analisar_tipo()
                    arg.variancia = variancia
                    argumentos.append(arg)
                if not self._aceitar(","):
                    break
            self._esperar(">")

        # Tipo de função com receptor: T.(A, B) -> R, equivalente a
        # (T, A, B) -> R para efeitos de geração de código.
        if self._verificar(".") and self._espiar().valor == "(":
            self._avancar()  # .
            self._esperar("(")
            parametros: list[TipoNo] = []
            nomes: list[str | None] = []
            if not self._verificar(")"):
                while True:
                    nome_param = None
                    if (
                        self._verificar_tipo(TipoToken.IDENTIFICADOR)
                        and self._espiar().valor == ":"
                    ):
                        nome_param = self._avancar().valor
                        self._avancar()
                    parametros.append(self._analisar_tipo())
                    nomes.append(nome_param)
                    if not self._aceitar(","):
                        break
            self._esperar(")")
            self._esperar("->", "esperado '->' no tipo de função com receptor")
            retorno = self._analisar_tipo()
            receptor = TipoNo(".".join(nome_partes), argumentos)
            tipo_funcao = TipoNo(
                "Function",
                eh_funcao=True,
                parametros_funcao=[receptor] + parametros,
                nomes_parametros_funcao=[None] + nomes,
                retorno_funcao=retorno,
            )
            if self._aceitar("?"):
                tipo_funcao.anulavel = True
            return self._posicionar(tipo_funcao, token)

        anulavel = bool(self._aceitar("?"))
        return self._posicionar(
            TipoNo(".".join(nome_partes), argumentos, anulavel), token
        )

    # ----------------------------------------------------------------- comandos
    def _analisar_bloco(self) -> Bloco:
        token = self._esperar("{")
        comandos: list[No] = []
        while not self._verificar("}") and not self._verificar_tipo(TipoToken.FIM):
            comandos.append(self._analisar_comando())
        self._esperar("}", "esperado '}' para fechar o bloco")
        return self._posicionar(Bloco(comandos), token)

    def _analisar_comando(self) -> No:
        if self._verificar("{"):
            return self._analisar_bloco()

        if self._aceitar(";"):
            return ComandoVazio()

        if self._verificar("@"):
            self._pular_anotacao()
            return self._analisar_comando()

        if self._verificar("if"):
            return self._analisar_se()

        if self._verificar("when"):
            return self._analisar_quando()

        if self._verificar("while"):
            return self._analisar_enquanto()

        if self._verificar("do"):
            return self._analisar_faca_enquanto()

        if self._verificar("for"):
            return self._analisar_para()

        if self._verificar("return"):
            token = self._avancar()
            expressao = None
            if (
                not self._verificar("}")
                and not self._verificar(";")
                and not self._verificar_tipo(TipoToken.FIM)
                and self._atual().linha == token.linha
            ):
                expressao = self._analisar_expressao()
            self._pular_ponto_e_virgula()
            return self._posicionar(Retorne(expressao), token)

        if self._verificar("break") or self._verificar("continue"):
            token = self._avancar()
            rotulo = None
            if self._aceitar("@"):
                rotulo = self._esperar_identificador("esperado rótulo após '@'").valor
            self._pular_ponto_e_virgula()
            classe = Quebre if token.valor == "break" else Continue
            return self._posicionar(classe(rotulo), token)

        if self._verificar("throw"):
            token = self._avancar()
            expressao = self._analisar_expressao()
            self._pular_ponto_e_virgula()
            return self._posicionar(Lance(expressao), token)

        if self._verificar("try"):
            return self._analisar_tente()

        if self._verificar("val") or self._verificar("var"):
            mods = self._analisar_modificadores()
            if self._verificar("fun"):
                return self._analisar_funcao(mods)
            return self._analisar_propriedade(mods)

        if self._verificar("fun"):
            mods = self._analisar_modificadores()
            return self._analisar_funcao(mods)

        # Rótulo: identificador seguido de '@' e de um comando rotulável.
        if (
            self._verificar_tipo(TipoToken.IDENTIFICADOR)
            and self._espiar().valor == "@"
            and self._espiar(2).valor in {"for", "while", "do", "{", "when"}
        ):
            token = self._avancar()
            rotulo = token.valor
            self._avancar()  # @
            comando = self._analisar_comando()
            return self._posicionar(ComandoRotulado(rotulo, comando), token)

        token = self._atual()
        expressao = self._analisar_expressao()
        if self._atual().tipo is TipoToken.OPERADOR and self._atual().valor in OPERADORES_ATRIBUICAO:
            operador = self._avancar().valor
            valor = self._analisar_expressao()
            self._pular_ponto_e_virgula()
            return self._posicionar(Atribuicao(expressao, operador, valor), token)
        self._pular_ponto_e_virgula()
        return self._posicionar(ExpressaoComando(expressao), token)

    def _analisar_se(self) -> Se:
        token = self._esperar("if")
        self._esperar("(", "esperado '(' após 'if'")
        condicao = self._analisar_expressao()
        self._esperar(")")
        entao = self._analisar_comando()
        senao = None
        if self._aceitar("else"):
            senao = self._analisar_comando()
        return self._posicionar(Se(condicao, entao, senao), token)

    def _analisar_quando(self) -> Quando:
        token = self._esperar("when")
        sujeito = None
        if self._aceitar("("):
            sujeito = self._analisar_expressao()
            self._esperar(")")
        self._esperar("{", "esperado '{' após 'when'")

        entradas: list[EntradaQuando] = []
        while not self._verificar("}") and not self._verificar_tipo(TipoToken.FIM):
            if self._aceitar(";") or self._aceitar(","):
                continue
            token_entrada = self._atual()
            if self._verificar("else"):
                self._avancar()
                self._esperar("->", "esperado '->' após 'else'")
                corpo = self._analisar_corpo_quando()
                entradas.append(
                    self._posicionar(EntradaQuando([], corpo, eh_else=True), token_entrada)
                )
                self._aceitar(";")
                continue

            condicoes: list[CondicaoQuando] = []
            while True:
                token_cond = self._atual()
                if self._verificar("in"):
                    self._avancar()
                    valor = self._analisar_expressao()
                    condicoes.append(
                        self._posicionar(CondicaoQuando("em", valor), token_cond)
                    )
                elif self._verificar("!") and self._espiar().valor == "in":
                    self._avancar()
                    self._avancar()
                    valor = self._analisar_expressao()
                    condicoes.append(
                        self._posicionar(CondicaoQuando("nao_em", valor), token_cond)
                    )
                elif self._verificar("is"):
                    self._avancar()
                    tipo = self._analisar_tipo()
                    condicoes.append(
                        self._posicionar(CondicaoQuando("eh", tipo), token_cond)
                    )
                elif self._verificar("!") and self._espiar().valor == "is":
                    self._avancar()
                    self._avancar()
                    tipo = self._analisar_tipo()
                    condicoes.append(
                        self._posicionar(CondicaoQuando("nao_eh", tipo), token_cond)
                    )
                else:
                    valor = self._analisar_expressao()
                    condicoes.append(
                        self._posicionar(CondicaoQuando("valor", valor), token_cond)
                    )
                if not self._aceitar(","):
                    break

            self._esperar("->", "esperado '->' na entrada do 'when'")
            corpo = self._analisar_corpo_quando()
            entradas.append(
                self._posicionar(EntradaQuando(condicoes, corpo, eh_else=False), token_entrada)
            )
            self._aceitar(";")

        self._esperar("}", "esperado '}' para fechar o 'when'")
        return self._posicionar(Quando(sujeito, entradas), token)

    def _analisar_corpo_quando(self) -> No:
        if self._verificar("{"):
            return self._analisar_bloco()
        anterior = self._corpo_quando_simples
        self._corpo_quando_simples = True
        try:
            return self._analisar_comando()
        finally:
            self._corpo_quando_simples = anterior

    def _analisar_enquanto(self) -> Enquanto:
        token = self._esperar("while")
        self._esperar("(", "esperado '(' após 'while'")
        condicao = self._analisar_expressao()
        self._esperar(")")
        corpo = self._analisar_comando()
        return self._posicionar(Enquanto(condicao, corpo), token)

    def _analisar_faca_enquanto(self) -> FacaEnquanto:
        token = self._esperar("do")
        corpo = self._analisar_comando()
        self._esperar("while", "esperado 'while' após o corpo do 'do'")
        self._esperar("(")
        condicao = self._analisar_expressao()
        self._esperar(")")
        self._pular_ponto_e_virgula()
        return self._posicionar(FacaEnquanto(corpo, condicao), token)

    def _analisar_para(self) -> Para:
        token = self._esperar("for")
        self._esperar("(", "esperado '(' após 'for'")

        nomes: list[str] = []
        tipos: list[TipoNo | None] = []
        if self._verificar("("):
            self._avancar()
            while not self._verificar(")"):
                nome = self._esperar_identificador("esperado nome na desestruturação do for")
                tipo = None
                if self._aceitar(":"):
                    tipo = self._analisar_tipo()
                nomes.append(nome.valor)
                tipos.append(tipo)
                if not self._aceitar(","):
                    break
            self._esperar(")")
        else:
            nome = self._esperar_identificador("esperado variável do 'for'")
            nomes.append(nome.valor)
            tipos.append(None)

        self._esperar("in", "esperado 'in' no comando 'for'")
        iteravel = self._analisar_expressao()
        self._esperar(")")
        corpo = self._analisar_comando()
        return self._posicionar(Para(nomes, tipos, iteravel, corpo), token)

    def _analisar_tente(self) -> Tente:
        token = self._esperar("try")
        corpo = self._analisar_bloco()
        capturas: list[Captura] = []
        while self._verificar("catch"):
            token_catch = self._avancar()
            self._esperar("(")
            nome = self._esperar_identificador("esperado nome da exceção")
            self._esperar(":")
            tipo = self._analisar_tipo()
            self._esperar(")")
            bloco = self._analisar_bloco()
            capturas.append(
                self._posicionar(Captura(nome.valor, tipo, bloco), token_catch)
            )
        finalmente = None
        if self._verificar("finally"):
            self._avancar()
            finalmente = self._analisar_bloco()
        return self._posicionar(Tente(corpo, capturas, finalmente), token)

    # -------------------------------------------------------------- expressões
    def _analisar_expressao(self) -> No:
        return self._analisar_disjuncao()

    def _analisar_disjuncao(self) -> No:
        expr = self._analisar_conjuncao()
        while self._verificar("||"):
            token = self._avancar()
            direita = self._analisar_conjuncao()
            expr = self._posicionar(Binario("||", expr, direita), token)
        return expr

    def _analisar_conjuncao(self) -> No:
        expr = self._analisar_igualdade()
        while self._verificar("&&"):
            token = self._avancar()
            direita = self._analisar_igualdade()
            expr = self._posicionar(Binario("&&", expr, direita), token)
        return expr

    def _analisar_igualdade(self) -> No:
        expr = self._analisar_comparacao()
        while self._eh_operador("==", "!=", "===", "!=="):
            token = self._avancar()
            direita = self._analisar_comparacao()
            expr = self._posicionar(Binario(token.valor, expr, direita), token)
        return expr

    def _analisar_comparacao(self) -> No:
        expr = self._analisar_checagem_tipo()
        while self._eh_operador("<", ">", "<=", ">="):
            token = self._avancar()
            direita = self._analisar_checagem_tipo()
            expr = self._posicionar(Binario(token.valor, expr, direita), token)
        return expr

    def _analisar_checagem_tipo(self) -> No:
        expr = self._analisar_elvis()
        while True:
            if self._corpo_quando_simples and self._token_em_nova_linha():
                # Em um corpo de 'when' sem chaves, um 'in'/'is' no início de
                # nova linha pertence à próxima entrada, não é operador.
                if self._verificar("in") or self._verificar("is"):
                    break
                if self._verificar("!") and self._espiar().valor in {"in", "is"}:
                    break
            if self._verificar("in"):
                token = self._avancar()
                direita = self._analisar_elvis()
                expr = self._posicionar(Binario("in", expr, direita), token)
                continue
            if self._verificar("!") and self._espiar().valor == "in":
                token = self._avancar()
                self._avancar()
                direita = self._analisar_elvis()
                expr = self._posicionar(Binario("!in", expr, direita), token)
                continue
            if self._verificar("is"):
                token = self._avancar()
                tipo = self._analisar_tipo()
                expr = self._posicionar(Binario("is", expr, tipo), token)
                continue
            if self._verificar("!") and self._espiar().valor == "is":
                token = self._avancar()
                self._avancar()
                tipo = self._analisar_tipo()
                expr = self._posicionar(Binario("!is", expr, tipo), token)
                continue
            break
        return expr

    def _analisar_elvis(self) -> No:
        expr = self._analisar_infixo()
        if self._verificar("?:"):
            token = self._avancar()
            direita = self._analisar_elvis()  # associativo à direita
            expr = self._posicionar(Elvis(expr, direita), token)
        return expr

    def _analisar_infixo(self) -> No:
        expr = self._analisar_range()
        while (
            self._atual().tipo is TipoToken.IDENTIFICADOR
            and self._atual().valor in OPERADORES_INFIXOS
            and self._inicia_expressao(self._espiar())
        ):
            token = self._avancar()
            direita = self._analisar_range()
            expr = self._posicionar(Infixo(token.valor, expr, direita), token)
        return expr

    def _analisar_range(self) -> No:
        expr = self._analisar_aditivo()
        while self._eh_operador("..", "..<"):
            token = self._avancar()
            direita = self._analisar_aditivo()
            expr = self._posicionar(Binario(token.valor, expr, direita), token)
        return expr

    def _analisar_aditivo(self) -> No:
        expr = self._analisar_multiplicativo()
        while self._eh_operador("+", "-"):
            token = self._avancar()
            direita = self._analisar_multiplicativo()
            expr = self._posicionar(Binario(token.valor, expr, direita), token)
        return expr

    def _analisar_multiplicativo(self) -> No:
        expr = self._analisar_conversao()
        while self._eh_operador("*", "/", "%"):
            token = self._avancar()
            direita = self._analisar_conversao()
            expr = self._posicionar(Binario(token.valor, expr, direita), token)
        return expr

    def _analisar_conversao(self) -> No:
        expr = self._analisar_prefixo()
        while self._verificar("as"):
            token = self._avancar()
            seguro = bool(self._aceitar("?"))
            tipo = self._analisar_tipo()
            expr = self._posicionar(ConversaoAs(expr, tipo, seguro), token)
        return expr

    def _analisar_prefixo(self) -> No:
        if self._eh_operador("-", "+", "!", "++", "--"):
            token = self._avancar()
            operando = self._analisar_prefixo()
            return self._posicionar(Unario(token.valor, operando, prefixo=True), token)
        return self._analisar_posfixo()

    def _analisar_posfixo(self) -> No:
        expr = self._analisar_primario()

        while True:
            if self._verificar("<") and isinstance(expr, (Identificador, AcessoMembro)):
                salvo = self.pos
                try:
                    argumentos_tipo = self._analisar_argumentos_tipo()
                    if self._verificar("(") or self._verificar("{") or self._verificar("."):
                        expr.argumentos_tipo = argumentos_tipo
                        continue
                    self.pos = salvo
                except ErroSintatico:
                    self.pos = salvo

            if self._verificar("("):
                token = self._avancar()
                argumentos = self._analisar_argumentos()
                self._esperar(")")
                expr = self._posicionar(Chamada(expr, argumentos), token)
                continue

            if self._verificar("."):
                token = self._avancar()
                nome = self._esperar_identificador("esperado nome do membro")
                expr = self._posicionar(AcessoMembro(expr, nome.valor, False), token)
                continue

            if self._verificar("?."):
                token = self._avancar()
                nome = self._esperar_identificador("esperado nome do membro")
                expr = self._posicionar(AcessoMembro(expr, nome.valor, True), token)
                continue

            if self._verificar("["):
                token = self._avancar()
                indice = self._analisar_expressao()
                self._esperar("]")
                expr = self._posicionar(Indexacao(expr, indice), token)
                continue

            if self._verificar("!!"):
                token = self._avancar()
                expr = self._posicionar(NaoNulo(expr), token)
                continue

            if self._eh_operador("++", "--"):
                token = self._avancar()
                expr = self._posicionar(Unario(token.valor, expr, prefixo=False), token)
                continue

            if self._verificar("::"):
                token = self._avancar()
                if self._verificar("class"):
                    self._avancar()
                    expr = self._posicionar(ReferenciaClasse(expr), token)
                    continue
                raise self._erro(
                    "referências a métodos/propriedades (::nome) não são suportadas",
                    token,
                )

            # Lambda final (trailing lambda)
            if self._verificar("{"):
                if isinstance(expr, Chamada):
                    token = self._atual()
                    lambda_no = self._analisar_lambda()
                    expr.argumentos.append(
                        self._posicionar(Argumento(None, lambda_no), token)
                    )
                    continue
                if isinstance(expr, (Identificador, AcessoMembro)):
                    token = self._atual()
                    lambda_no = self._analisar_lambda()
                    expr = self._posicionar(
                        Chamada(expr, [self._posicionar(Argumento(None, lambda_no), token)]),
                        token,
                    )
                    continue

            break

        return expr

    def _analisar_argumentos_tipo(self) -> list[TipoNo]:
        self._esperar("<")
        argumentos: list[TipoNo] = []
        while not self._verificar(">"):
            argumentos.append(self._analisar_tipo())
            if not self._aceitar(","):
                break
        self._esperar(">", "esperado '>' para fechar os argumentos de tipo")
        return argumentos

    def _analisar_argumentos(self) -> list[Argumento]:
        argumentos: list[Argumento] = []
        if self._verificar(")"):
            return argumentos
        while True:
            token = self._atual()
            if self._verificar("*"):
                raise self._erro("argumentos com espalhamento (*) não são suportados")
            nome = None
            if (
                self._verificar_tipo(TipoToken.IDENTIFICADOR)
                and self._espiar().valor == "="
            ):
                nome = self._avancar().valor
                self._avancar()  # =
            valor = self._analisar_expressao()
            argumentos.append(self._posicionar(Argumento(nome, valor), token))
            if not self._aceitar(","):
                break
            if self._verificar(")"):
                break
        return argumentos

    def _analisar_primario(self) -> No:
        token = self._atual()

        if self._verificar_tipo(TipoToken.INTEIRO):
            self._avancar()
            valor = token.numero
            tipo = "Long" if isinstance(valor, int) and not (-(2**31) <= valor <= 2**31 - 1) else "Int"
            return self._posicionar(Literal(valor, tipo, token.bruto or token.valor), token)

        if self._verificar_tipo(TipoToken.LONGO):
            self._avancar()
            return self._posicionar(Literal(token.numero, "Long", token.bruto or token.valor), token)

        if self._verificar_tipo(TipoToken.FLUTUANTE):
            self._avancar()
            return self._posicionar(Literal(token.numero, "Float", token.bruto or token.valor), token)

        if self._verificar_tipo(TipoToken.REAL):
            self._avancar()
            return self._posicionar(Literal(token.numero, "Double", token.bruto or token.valor), token)

        if self._verificar_tipo(TipoToken.CARACTERE):
            self._avancar()
            return self._posicionar(Literal(token.valor, "Char", token.bruto or token.valor), token)

        if self._verificar_tipo(TipoToken.TEXTO):
            self._avancar()
            return self._analisar_texto(token)

        if self._verificar("true") or self._verificar("false"):
            self._avancar()
            return self._posicionar(
                Literal(token.valor == "true", "Boolean", token.valor), token
            )

        if self._verificar("null"):
            self._avancar()
            return self._posicionar(Literal(None, "Null", "null"), token)

        if self._verificar("this"):
            self._avancar()
            if self._aceitar("@"):
                self._esperar_identificador("esperado rótulo após 'this@'")
            return self._posicionar(Este(), token)

        if self._verificar("super"):
            self._avancar()
            if self._verificar("<"):
                self._avancar()
                self._analisar_tipo()
                self._esperar(">")
            if self._aceitar("@"):
                self._esperar_identificador("esperado rótulo após 'super@'")
            return self._posicionar(Super(), token)

        if self._verificar_tipo(TipoToken.IDENTIFICADOR):
            self._avancar()
            return self._posicionar(Identificador(token.valor), token)

        if self._verificar("("):
            self._avancar()
            expr = self._analisar_expressao()
            self._esperar(")")
            return expr

        if self._verificar("{"):
            return self._analisar_lambda()

        if self._verificar("if"):
            return self._analisar_se()

        if self._verificar("when"):
            return self._analisar_quando()

        if self._verificar("try"):
            return self._analisar_tente()

        if self._verificar("object"):
            raise self._erro("expressões 'object' não são suportadas")

        raise self._erro(f"expressão inesperada: {token.valor!r}", token)

    def _analisar_texto(self, token: Token) -> TextoInterpolado:
        partes: list[ParteTexto | No] = []
        for parte in token.partes or []:
            if isinstance(parte, ParteTexto):
                partes.append(parte)
            else:
                assert isinstance(parte, ParteExpressao)
                sub_tokens = AnalisadorLexico(parte.codigo).analisar()
                # Ajusta as posições dos subtokens para o arquivo original.
                for sub in sub_tokens:
                    if sub.linha == 1:
                        sub.coluna += parte.coluna - 1
                    sub.linha += parte.linha - 1
                sub_parser = AnalisadorSintatico(sub_tokens, parte.codigo)
                expr = sub_parser._analisar_expressao()
                if not sub_parser._verificar_tipo(TipoToken.FIM):
                    raise sub_parser._erro(
                        f"código inesperado na interpolação: {sub_parser._atual().valor!r}"
                    )
                expr.posicionar(parte.linha, parte.coluna)
                partes.append(expr)
        return self._posicionar(TextoInterpolado(partes), token)

    def _analisar_lambda(self) -> Lambda:
        token = self._esperar("{")
        parametros: list[Parametro] = []
        tem_seta = False

        if self._lambda_tem_parametros():
            tem_seta = True
            destruturada = self._aceitar("(") is not None
            if not self._verificar("->"):
                while True:
                    if destruturada and self._verificar(")"):
                        break
                    nome = self._esperar_identificador("esperado parâmetro da lambda")
                    tipo = None
                    if self._aceitar(":"):
                        tipo = self._analisar_tipo()
                    parametros.append(
                        self._posicionar(Parametro(nome.valor, tipo), nome)
                    )
                    if not self._aceitar(","):
                        break
                if destruturada:
                    self._esperar(")")
            self._esperar("->", "esperado '->' nos parâmetros da lambda")

        comandos: list[No] = []
        while not self._verificar("}") and not self._verificar_tipo(TipoToken.FIM):
            comandos.append(self._analisar_comando())
        self._esperar("}", "esperado '}' para fechar a lambda")
        return self._posicionar(
            Lambda(parametros, Bloco(comandos).posicionar(token.linha, token.coluna), tem_seta),
            token,
        )

    def _lambda_tem_parametros(self) -> bool:
        if self._verificar("->"):
            return True
        if self._verificar("("):
            # Pode ser desestruturação de parâmetros: (a, b) -> ...
            profundidade = 0
            p = self.pos
            while p < len(self.tokens):
                v = self.tokens[p].valor
                if v == "(":
                    profundidade += 1
                elif v == ")":
                    profundidade -= 1
                    if profundidade == 0:
                        return self.tokens[min(p + 1, len(self.tokens) - 1)].valor == "->"
                elif v == "}":
                    return False
                p += 1
            return False
        if self._verificar_tipo(TipoToken.IDENTIFICADOR):
            nxt = self._espiar().valor
            return nxt in {",", "->", ":"}
        return False

    # --------------------------------------------------------------- auxiliares
    def _inicia_expressao(self, token: Token) -> bool:
        if token.tipo in INICIO_EXPRESSAO_TIPOS:
            return True
        return token.valor in {
            "true",
            "false",
            "null",
            "this",
            "super",
            "if",
            "when",
            "try",
            "object",
            "(",
            "{",
            "-",
            "+",
            "!",
            "++",
            "--",
        }
