"""Análise semântica leve: tabela de símbolos e inferência de tipos.

O objetivo não é reproduzir toda a checagem de tipos de Kotlin, mas obter
informação suficiente para gerar Java correto: distinguir tipos primitivos de
referências, resolver membros, operadores, lambdas, argumentos nomeados e
valores padrão.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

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
    EntradaQuando,
    Enquanto,
    Este,
    ExpressaoComando,
    FacaEnquanto,
    Identificador,
    Indexacao,
    Infixo,
    Lambda,
    Lance,
    Literal,
    NaoNulo,
    No,
    Para,
    Parametro,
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
from .erros import ErroSemantico
from .tokens import ParteTexto
from .tipos import (
    DESCONHECIDO,
    T_ANY,
    T_BOOLEAN,
    T_CHAR,
    T_DOUBLE,
    T_FLOAT,
    T_INT,
    T_INT_NULL,
    T_LONG,
    T_NOTHING,
    T_NULL,
    T_STRING,
    T_STRING_NULL,
    T_UNIT,
    Tipo,
    tipo_array,
    tipo_comum,
    tipo_de_nome,
    tipo_funcao,
    tipo_lista,
    tipo_mapa,
    tipo_range,
)

# ---------------------------------------------------------------------------
# Informações coletadas
# ---------------------------------------------------------------------------
@dataclass
class InfoParametro:
    nome: str
    tipo: Tipo
    valor_padrao: No | None = None
    vararg: bool = False
    modificadores: list[str] = field(default_factory=list)

    @property
    def obrigatorio(self) -> bool:
        return self.valor_padrao is None and not self.vararg


@dataclass
class InfoFuncao:
    nome: str
    parametros: list[InfoParametro]
    retorno: Tipo
    genericos: list = field(default_factory=list)
    classe: str | None = None
    eh_metodo: bool = False
    eh_estatico: bool = False
    declaracao: DeclaracaoFuncao | None = None
    tipo_recebedor: Tipo | None = None

    def aridade_minima(self) -> int:
        contador = 0
        for p in self.parametros:
            if p.vararg:
                break
            if p.valor_padrao is None:
                contador += 1
        return contador

    def aceita_quantidade(self, n: int) -> bool:
        if any(p.vararg for p in self.parametros):
            return n >= self.aridade_minima()
        return self.aridade_minima() <= n <= len(self.parametros)


@dataclass
class InfoPropriedade:
    nome: str
    tipo: Tipo
    mutavel: bool
    inicializador: No | None = None
    classe: str | None = None
    eh_estatica: bool = False
    declaracao: DeclaracaoVariavel | None = None
    eh_interface: bool = False
    override: bool = False


@dataclass
class InfoClasse:
    nome: str
    parametros: list[InfoParametro] = field(default_factory=list)
    propriedades: dict[str, InfoPropriedade] = field(default_factory=dict)
    metodos: dict[str, list[InfoFuncao]] = field(default_factory=dict)
    supertipos: list[SuperTipo] = field(default_factory=list)
    declaracao: DeclaracaoClasse | None = None
    eh_interface: bool = False
    eh_data: bool = False
    eh_enum: bool = False
    eh_sealed: bool = False
    eh_objeto: bool = False
    eh_companion: bool = False
    entradas_enum: dict[str, int] = field(default_factory=dict)
    construtores: list[InfoFuncao] = field(default_factory=list)
    membros: list[No] = field(default_factory=list)
    pai: str | None = None

    def buscar_metodo(
        self, nome: str, n_args: int, programa: "ProgramaTipos", visitados: set[str] | None = None
    ) -> InfoFuncao | None:
        visitados = visitados or set()
        if self.nome in visitados:
            return None
        visitados.add(self.nome)
        candidatos = self.metodos.get(nome, [])
        for candidato in candidatos:
            if candidato.aceita_quantidade(n_args):
                return candidato
        for supertipo in self.supertipos:
            alvo = programa.classes.get(supertipo.tipo.nome.split(".")[-1])
            if alvo:
                achado = alvo.buscar_metodo(nome, n_args, programa, visitados)
                if achado:
                    return achado
        return None

    def buscar_propriedade(
        self, nome: str, programa: "ProgramaTipos", visitados: set[str] | None = None
    ) -> InfoPropriedade | None:
        visitados = visitados or set()
        if self.nome in visitados:
            return None
        visitados.add(self.nome)
        if nome in self.propriedades:
            return self.propriedades[nome]
        for supertipo in self.supertipos:
            alvo = programa.classes.get(supertipo.tipo.nome.split(".")[-1])
            if alvo:
                achado = alvo.buscar_propriedade(nome, programa, visitados)
                if achado:
                    return achado
        return None


@dataclass
class Simbolo:
    nome: str
    tipo: Tipo
    mutavel: bool = False
    origem: Any = None
    tipo_original: Tipo | None = None


class Escopo:
    def __init__(self, pai: "Escopo | None" = None) -> None:
        self.pai = pai
        self.simbolos: dict[str, Simbolo] = {}

    def definir(
        self,
        nome: str,
        tipo: Tipo,
        mutavel: bool = False,
        origem: Any = None,
        tipo_original: Tipo | None = None,
    ) -> Simbolo:
        simbolo = Simbolo(nome, tipo, mutavel, origem, tipo_original)
        self.simbolos[nome] = simbolo
        return simbolo

    def buscar(self, nome: str) -> Simbolo | None:
        escopo: Escopo | None = self
        while escopo is not None:
            if nome in escopo.simbolos:
                return escopo.simbolos[nome]
            escopo = escopo.pai
        return None


@dataclass
class InfoMembro:
    genero: str  # 'propriedade', 'metodo', 'builtin', 'enum', 'classe'
    tipo: Tipo
    propriedade: InfoPropriedade | None = None
    metodo: InfoFuncao | None = None
    nome_builtin: str | None = None


@dataclass
class InfoIndexacao:
    genero: str  # 'lista', 'array', 'mapa', 'texto', 'usuario', 'desconhecida'
    tipo: Tipo
    metodo: InfoFuncao | None = None


@dataclass
class InfoBinario:
    genero: str  # 'nativo', 'texto', 'operador', 'comparacao', 'contains', 'range'
    metodo: str | None = None
    retorno: Tipo = DESCONHECIDO


@dataclass
class InfoChamada:
    genero: str  # 'topo', 'metodo', 'construtor', 'builtin', 'funcao_valor', 'estatica', 'desconhecida'
    nome: str
    retorno: Tipo = DESCONHECIDO
    funcao: InfoFuncao | None = None
    classe: InfoClasse | None = None
    argumentos_ordenados: list[Argumento] | None = None
    receptor: No | None = None
    nome_builtin: str | None = None
    tipo_receptor: Tipo | None = None
    eh_seguro: bool = False


@dataclass
class InfoLaco:
    genero: str  # 'range', 'colecao', 'mapa', 'indices', 'desconhecida'
    tipo_elemento: Tipo = DESCONHECIDO
    tipo_chave: Tipo = DESCONHECIDO
    tipo_valor: Tipo = DESCONHECIDO
    inicio: No | None = None
    fim: No | None = None
    passo: No | None = None
    descendente: bool = False
    inclusivo: bool = True
    tipo_indice: Tipo = T_INT


# ---------------------------------------------------------------------------
# Nomes conhecidos
# ---------------------------------------------------------------------------
PRIMITIVOS = {
    "Int": T_INT,
    "Long": T_LONG,
    "Float": T_FLOAT,
    "Double": T_DOUBLE,
    "Boolean": T_BOOLEAN,
    "Char": T_CHAR,
}

BUILTINS_TOPO = {
    "println",
    "print",
    "readLine",
    "readln",
    "readInt",
    "readLong",
    "readDouble",
    "thread",
    "repeat",
    "listOf",
    "mutableListOf",
    "setOf",
    "mutableSetOf",
    "mapOf",
    "mutableMapOf",
    "arrayOf",
    "intArrayOf",
    "longArrayOf",
    "doubleArrayOf",
    "charArrayOf",
    "booleanArrayOf",
    "emptyList",
    "emptySet",
    "emptyMap",
    "Regex",
    "Pair",
    "Triple",
    "require",
    "check",
    "error",
    "maxOf",
    "minOf",
    "abs",
    "sqrt",
    "pow",
    "print",
}

NOMES_JAVA_CONHECIDOS = {
    "System",
    "Math",
    "Integer",
    "Long",
    "Double",
    "Float",
    "Boolean",
    "Character",
    "String",
    "StringBuilder",
    "Thread",
    "AtomicInteger",
    "ReentrantLock",
    "LinkedBlockingQueue",
    "ConcurrentHashMap",
    "TimeUnit",
    "Arrays",
    "Collections",
    "Objects",
    "RuntimeException",
    "Exception",
    "Error",
    "IllegalStateException",
    "IllegalArgumentException",
    "IndexOutOfBoundsException",
    "NumberFormatException",
    "NullPointerException",
    "UnsupportedOperationException",
    "BufferedReader",
    "StringReader",
    "IOException",
    "AutoCloseable",
    "Comparable",
}

# Métodos de String e tipos numéricos
METODOS_TEXTO_RETORNO: dict[str, Tipo] = {
    "uppercase": T_STRING,
    "lowercase": T_STRING,
    "trim": T_STRING,
    "trimEnd": T_STRING,
    "trimStart": T_STRING,
    "trimIndent": T_STRING,
    "replace": T_STRING,
    "substring": T_STRING,
    "padStart": T_STRING,
    "padEnd": T_STRING,
    "repeat": T_STRING,
    "format": T_STRING,
    "toString": T_STRING,
    "toInt": T_INT,
    "toIntOrNull": T_INT_NULL,
    "toLong": T_LONG,
    "toLongOrNull": T_LONG.com_anulavel(),
    "toDouble": T_DOUBLE,
    "toDoubleOrNull": T_DOUBLE.com_anulavel(),
    "toFloat": T_FLOAT,
    "toBoolean": T_BOOLEAN,
    "toCharArray": Tipo("CharArray"),
    "length": T_INT,
    "count": T_INT,
    "indexOf": T_INT,
    "lastIndexOf": T_INT,
    "compareTo": T_INT,
    "startsWith": T_BOOLEAN,
    "endsWith": T_BOOLEAN,
    "contains": T_BOOLEAN,
    "isEmpty": T_BOOLEAN,
    "isNotEmpty": T_BOOLEAN,
    "isBlank": T_BOOLEAN,
    "isNotBlank": T_BOOLEAN,
    "matches": T_BOOLEAN,
    "equals": T_BOOLEAN,
    "hashCode": T_INT,
    "split": tipo_lista(T_STRING),
    "lines": tipo_lista(T_STRING),
}

METODOS_NUMERO_RETORNO: dict[str, Tipo] = {
    "toString": T_STRING,
    "toInt": T_INT,
    "toLong": T_LONG,
    "toDouble": T_DOUBLE,
    "toFloat": T_FLOAT,
    "toChar": T_CHAR,
    "toByte": T_INT,
    "toShort": T_INT,
    "compareTo": T_INT,
    "coerceAtLeast": DESCONHECIDO,
    "coerceAtMost": DESCONHECIDO,
    "absoluteValue": DESCONHECIDO,
    "inc": DESCONHECIDO,
    "dec": DESCONHECIDO,
    "rangeTo": DESCONHECIDO,
    "and": DESCONHECIDO,
    "or": DESCONHECIDO,
    "xor": DESCONHECIDO,
    "shl": DESCONHECIDO,
    "shr": DESCONHECIDO,
}


class ProgramaTipos:
    def __init__(self, programa: Programa) -> None:
        self.programa = programa
        self.classes: dict[str, InfoClasse] = {}
        self.funcoes: dict[str, list[InfoFuncao]] = {}
        self.propriedades: dict[str, InfoPropriedade] = {}
        self.aliases: dict[str, TipoNo] = {}
        self.todas_funcoes: list[InfoFuncao] = []
        self.todas_propriedades: list[InfoPropriedade] = []
        self.nomes_classes: set[str] = set()
        self.nomes_genericos: set[str] = set()


# ---------------------------------------------------------------------------
# Analisador
# ---------------------------------------------------------------------------
class AnalisadorTipos:
    def __init__(self, programa: Programa) -> None:
        self.programa = programa
        self.info = ProgramaTipos(programa)
        self.em_andamento: set[int] = set()
        self.inferidas: set[int] = set()
        self.classe_atual: InfoClasse | None = None
        self.funcao_atual: InfoFuncao | None = None
        self.tipos_retorno: list[Tipo] = []

    # ------------------------------------------------------------------ api
    def analisar(self) -> ProgramaTipos:
        self._coletar()
        # Propriedades de topo primeiro (podem ser usadas por funções).
        for prop in list(self.info.propriedades.values()):
            self._inferir_propriedade(prop, None)
        for classe in list(self.info.classes.values()):
            self._inferir_propriedades_classe(classe)
        for funcao in self.info.todas_funcoes:
            self._inferir_funcao(funcao)
        for classe in list(self.info.classes.values()):
            self._inferir_construtores_classe(classe)
        return self.info

    def _inferir_construtores_classe(self, classe: InfoClasse) -> None:
        declaracao = classe.declaracao
        if declaracao is None:
            return
        escopo_base = Escopo(self._escopo_global())
        self._adicionar_membros_ao_escopo(escopo_base, classe)
        for parametro in classe.parametros:
            escopo_base.definir(parametro.nome, parametro.tipo, False, parametro)
        # argumentos do supertipo no construtor primário
        for supertipo in declaracao.supertipos:
            if supertipo.argumentos:
                for arg in supertipo.argumentos:
                    valor = arg.valor if isinstance(arg, Argumento) else arg
                    self.inferir_expr(valor, escopo_base, classe, None)
        # construtores secundários
        for membro in declaracao.membros:
            if isinstance(membro, ConstrutorSecundario):
                escopo = Escopo(escopo_base)
                for p in membro.parametros:
                    tipo = self._mapear_tipo(p.tipo) if p.tipo else DESCONHECIDO
                    escopo.definir(p.nome, tipo, False, p)
                if membro.delegacao is not None:
                    for arg in membro.delegacao.argumentos:
                        self.inferir_expr(arg.valor, escopo, classe, None)
                for comando in membro.corpo.comandos:
                    self.inferir_comando(comando, escopo, classe, None)
            elif isinstance(membro, BlocoInit):
                for comando in membro.corpo.comandos:
                    self.inferir_comando(comando, escopo_base, classe, None)

    # -------------------------------------------------------------- coleta
    def _coletar(self) -> None:
        self._registrar_nomes_classes(self.programa.declaracoes)
        self._registrar_aliases(self.programa.declaracoes)
        for declaracao in self.programa.declaracoes:
            self._coletar_declaracao(declaracao, None)

    def _registrar_aliases(self, declaracoes: list[No]) -> None:
        for declaracao in declaracoes:
            if isinstance(declaracao, AliasTipo):
                self.info.aliases[declaracao.nome] = declaracao.tipo
            elif isinstance(declaracao, DeclaracaoClasse):
                self._registrar_aliases(declaracao.membros)

    def _registrar_nomes_classes(self, declaracoes: list[No]) -> None:
        for declaracao in declaracoes:
            if isinstance(declaracao, DeclaracaoClasse):
                self.info.nomes_classes.add(declaracao.nome)
                self._registrar_nomes_classes(declaracao.membros)

    def _coletar_declaracao(self, no: No, classe: InfoClasse | None) -> None:
        if isinstance(no, DeclaracaoClasse):
            self._coletar_classe(no)
        elif isinstance(no, DeclaracaoFuncao):
            info = self._info_funcao(no, classe)
            self.info.todas_funcoes.append(info)
            if classe is None:
                self.info.funcoes.setdefault(info.nome, []).append(info)
            else:
                classe.metodos.setdefault(info.nome, []).append(info)
        elif isinstance(no, DeclaracaoVariavel):
            info = self._info_propriedade(no, classe)
            self.info.todas_propriedades.append(info)
            if classe is None:
                self.info.propriedades[info.nome] = info
        elif isinstance(no, AliasTipo):
            self.info.aliases[no.nome] = no.tipo

    def _coletar_classe(self, no: DeclaracaoClasse, pai: str | None = None) -> None:
        for g in no.genericos:
            self.info.nomes_genericos.add(g.nome)
        classe = InfoClasse(
            no.nome,
            supertipos=no.supertipos,
            declaracao=no,
            eh_interface=no.eh_interface,
            eh_data=no.eh_data,
            eh_enum=no.eh_enum,
            eh_sealed=no.eh_sealed,
            eh_objeto=no.eh_objeto,
            eh_companion=no.eh_companion,
            membros=no.membros,
            pai=pai,
        )
        self.info.classes[no.nome] = classe

        for parametro in no.parametros_construtor:
            tipo = self._mapear_tipo(parametro.tipo) if parametro.tipo else DESCONHECIDO
            info_param = InfoParametro(
                parametro.nome,
                tipo,
                parametro.valor_padrao,
                parametro.vararg,
                parametro.modificadores,
            )
            classe.parametros.append(info_param)
            if "val" in parametro.modificadores or "var" in parametro.modificadores:
                prop = InfoPropriedade(
                    parametro.nome,
                    tipo,
                    "var" in parametro.modificadores,
                    None,
                    classe.nome,
                    eh_estatica=no.eh_objeto or no.eh_companion,
                    override="override" in parametro.modificadores,
                )
                prop.declaracao = None
                classe.propriedades[parametro.nome] = prop

        # Construtor primário como assinatura de chamada.
        if no.parametros_construtor:
            classe.construtores.append(
                InfoFuncao(
                    no.nome,
                    [InfoParametro(p.nome, self._mapear_tipo(p.tipo) if p.tipo else DESCONHECIDO,
                                   p.valor_padrao, p.vararg, p.modificadores)
                     for p in no.parametros_construtor],
                    Tipo(no.nome, classe=no.nome),
                    classe=no.nome,
                    eh_metodo=False,
                    declaracao=None,
                )
            )

        for entrada in no.entradas_enum:
            classe.entradas_enum[entrada.nome] = len(classe.entradas_enum)

        for membro in no.membros:
            if isinstance(membro, DeclaracaoClasse):
                self._coletar_classe(membro, no.nome)
            elif isinstance(membro, DeclaracaoFuncao):
                info = self._info_funcao(membro, classe)
                info.eh_estatico = no.eh_objeto or no.eh_companion
                self.info.todas_funcoes.append(info)
                classe.metodos.setdefault(info.nome, []).append(info)
            elif isinstance(membro, DeclaracaoVariavel):
                prop = self._info_propriedade(membro, classe)
                prop.eh_estatica = no.eh_objeto or no.eh_companion
                prop.eh_interface = no.eh_interface
                prop.override = "override" in membro.modificadores
                self.info.todas_propriedades.append(prop)
                classe.propriedades[prop.nome] = prop
            elif isinstance(membro, ConstrutorSecundario):
                classe.construtores.append(
                    InfoFuncao(
                        no.nome,
                        [InfoParametro(p.nome, self._mapear_tipo(p.tipo) if p.tipo else DESCONHECIDO,
                                       p.valor_padrao, p.vararg, p.modificadores)
                         for p in membro.parametros],
                        Tipo(no.nome, classe=no.nome),
                        classe=no.nome,
                    )
                )

    def _info_funcao(self, no: DeclaracaoFuncao, classe: InfoClasse | None) -> InfoFuncao:
        for g in no.genericos:
            self.info.nomes_genericos.add(g.nome)
        parametros = [
            InfoParametro(
                p.nome,
                self._mapear_tipo(p.tipo) if p.tipo else DESCONHECIDO,
                p.valor_padrao,
                p.vararg,
                p.modificadores,
            )
            for p in no.parametros
        ]
        retorno = self._mapear_tipo(no.tipo_retorno) if no.tipo_retorno else DESCONHECIDO
        return InfoFuncao(
            no.nome,
            parametros,
            retorno,
            no.genericos,
            classe.nome if classe else None,
            eh_metodo=classe is not None,
            eh_estatico=bool(classe and (classe.eh_objeto or classe.eh_companion)),
            declaracao=no,
            tipo_recebedor=self._mapear_tipo(no.tipo_recebedor) if no.tipo_recebedor else None,
        )

    def _info_propriedade(
        self, no: DeclaracaoVariavel, classe: InfoClasse | None
    ) -> InfoPropriedade:
        tipo = self._mapear_tipo(no.tipo) if no.tipo else DESCONHECIDO
        return InfoPropriedade(
            no.nome,
            tipo,
            no.mutavel,
            no.inicializador,
            classe.nome if classe else None,
            declaracao=no,
            override="override" in no.modificadores,
        )

    # ------------------------------------------------------------- tipos
    def _mapear_tipo(self, no: TipoNo | None) -> Tipo:
        if no is None:
            return DESCONHECIDO
        if no.eh_funcao:
            params = [self._mapear_tipo(p) for p in no.parametros_funcao]
            retorno = self._mapear_tipo(no.retorno_funcao)
            return tipo_funcao(params, retorno, no.anulavel)

        nome_bruto = no.nome
        if nome_bruto in self.info.aliases:
            return self._mapear_tipo(self.info.aliases[nome_bruto]).com_anulavel(no.anulavel)
        nome = nome_bruto.split(".")[-1]
        mapa_simples = {
            "Int": T_INT,
            "Long": T_LONG,
            "Float": T_FLOAT,
            "Double": T_DOUBLE,
            "Boolean": T_BOOLEAN,
            "Char": T_CHAR,
            "String": T_STRING,
            "Any": T_ANY,
            "Unit": T_UNIT,
            "Nothing": T_NOTHING,
        }
        if nome in mapa_simples:
            return mapa_simples[nome].com_anulavel(no.anulavel)

        if no.argumentos and no.argumentos[0].nome == "*":
            args = [DESCONHECIDO]
        else:
            args = [self._mapear_tipo(a) for a in no.argumentos]

        if nome in {"IntRange", "CharRange", "LongRange"}:
            elemento = {"IntRange": T_INT, "CharRange": T_CHAR, "LongRange": T_LONG}[nome]
            return tipo_range(elemento).com_anulavel(no.anulavel)
        if nome == "Array" and args:
            return tipo_array(args[0]).com_anulavel(no.anulavel)
        if nome in {"IntArray", "LongArray", "FloatArray", "DoubleArray", "BooleanArray", "CharArray"}:
            return Tipo(nome, anulavel=no.anulavel)
        if nome in {"List", "MutableList", "Collection", "Iterable"}:
            return Tipo(nome, tuple(args) or (DESCONHECIDO,), no.anulavel)
        if nome in {"Set", "MutableSet"}:
            return Tipo(nome, tuple(args) or (DESCONHECIDO,), no.anulavel)
        if nome in {"Map", "MutableMap"}:
            return Tipo(nome, tuple(args) or (DESCONHECIDO, DESCONHECIDO), no.anulavel)
        if nome == "Pair":
            return Tipo("Pair", tuple(args) or (DESCONHECIDO, DESCONHECIDO), no.anulavel)
        if nome == "Triple":
            return Tipo("Triple", tuple(args) or (DESCONHECIDO, DESCONHECIDO, DESCONHECIDO), no.anulavel)
        if nome in self.info.nomes_classes or nome in self.info.classes:
            return Tipo(nome, tuple(args), no.anulavel, classe=nome)
        return Tipo(nome, tuple(args), no.anulavel)

    # -------------------------------------------------------- propriedades
    def _inferir_propriedade(
        self, prop: InfoPropriedade, classe: InfoClasse | None
    ) -> Tipo:
        if prop.inicializador is None:
            if prop.declaracao is not None:
                prop.declaracao.tipo = prop.tipo
            return prop.tipo

        escopo = Escopo(self._escopo_global())
        if classe is not None:
            self._adicionar_membros_ao_escopo(escopo, classe)
            for parametro in classe.parametros:
                escopo.definir(parametro.nome, parametro.tipo, origem=parametro)
        esperado = None if prop.tipo.eh_desconhecido else prop.tipo
        inferido = self.inferir_expr(prop.inicializador, escopo, classe, None, esperado)
        if prop.tipo.eh_desconhecido:
            prop.tipo = inferido
        if prop.declaracao is not None:
            prop.declaracao.tipo = prop.tipo
        return prop.tipo

    def _inferir_propriedades_classe(self, classe: InfoClasse) -> None:
        for prop in classe.propriedades.values():
            self._inferir_propriedade(prop, classe)

    # ------------------------------------------------------------ escopos
    def _escopo_global(self) -> Escopo:
        escopo = Escopo()
        for prop in self.info.propriedades.values():
            escopo.definir(prop.nome, prop.tipo, prop.mutavel, prop)
        for nome, funcoes in self.info.funcoes.items():
            # funções não são valores por padrão, mas guardamos a assinatura
            escopo.definir(nome, DESCONHECIDO, origem=funcoes)
        return escopo

    def _adicionar_membros_ao_escopo(self, escopo: Escopo, classe: InfoClasse) -> None:
        visitados: set[str] = set()

        def adicionar(info: InfoClasse) -> None:
            if info.nome in visitados:
                return
            visitados.add(info.nome)
            for prop in info.propriedades.values():
                escopo.definir(
                    prop.nome,
                    prop.tipo,
                    prop.mutavel,
                    prop,
                    tipo_original=prop.tipo,
                )
            for supertipo in info.supertipos:
                alvo = self.info.classes.get(supertipo.tipo.nome.split(".")[-1])
                if alvo:
                    adicionar(alvo)

        adicionar(classe)

    # --------------------------------------------------------------- funções
    def _inferir_funcao(self, funcao: InfoFuncao) -> Tipo:
        chave = id(funcao)
        if chave in self.inferidas:
            return funcao.retorno
        if chave in self.em_andamento:
            return funcao.retorno if not funcao.retorno.eh_desconhecido else T_UNIT

        self.em_andamento.add(chave)
        anterior_funcao = self.funcao_atual
        anterior_classe = self.classe_atual
        self.funcao_atual = funcao
        classe = self.info.classes.get(funcao.classe) if funcao.classe else None
        self.classe_atual = classe

        escopo = Escopo(self._escopo_global())
        if classe is not None:
            self._adicionar_membros_ao_escopo(escopo, classe)
        for parametro in funcao.parametros:
            escopo.definir(parametro.nome, parametro.tipo, False, parametro)

        declaracao = funcao.declaracao
        tipo_inferido = T_UNIT
        if declaracao is not None and declaracao.expressao_corpo is not None:
            esperado = funcao.retorno if not funcao.retorno.eh_desconhecido else None
            tipo_inferido = self.inferir_expr(
                declaracao.expressao_corpo, escopo, classe, funcao, esperado
            )
        elif declaracao is not None and declaracao.corpo is not None:
            self.tipos_retorno = []
            self.inferir_comando(declaracao.corpo, escopo, classe, funcao)
            retornos = [t for t in self.tipos_retorno if not t.eh_unidade]
            if retornos:
                tipo_inferido = retornos[0]
                for t in retornos[1:]:
                    tipo_inferido = tipo_comum(tipo_inferido, t)
            else:
                tipo_inferido = T_UNIT
        else:
            tipo_inferido = funcao.retorno if not funcao.retorno.eh_desconhecido else T_UNIT

        if funcao.retorno.eh_desconhecido:
            funcao.retorno = tipo_inferido
        if declaracao is not None:
            declaracao.tipo_retorno_inferido = funcao.retorno

        self.inferidas.add(chave)
        self.em_andamento.discard(chave)
        self.funcao_atual = anterior_funcao
        self.classe_atual = anterior_classe
        return funcao.retorno

    def _garantir_retorno(self, funcao: InfoFuncao) -> Tipo:
        if funcao.retorno.eh_desconhecido and funcao.declaracao is not None:
            return self._inferir_funcao(funcao)
        return funcao.retorno

    # ------------------------------------------------------------- comandos
    def inferir_comando(
        self,
        comando: No,
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
    ) -> Tipo:
        if isinstance(comando, Bloco):
            novo = Escopo(escopo)
            ultimo = T_UNIT
            for cmd in comando.comandos:
                ultimo = self.inferir_comando(cmd, novo, classe, funcao)
            comando.tipo = ultimo
            return ultimo

        if isinstance(comando, DeclaracaoVariavel):
            tipo = self._mapear_tipo(comando.tipo) if comando.tipo else None
            if comando.inicializador is not None:
                inferido = self.inferir_expr(
                    comando.inicializador, escopo, classe, funcao, tipo
                )
                if tipo is None or tipo.eh_desconhecido:
                    tipo = inferido
            if comando.delegado is not None:
                self.inferir_expr(comando.delegado, escopo, classe, funcao)
            if tipo is None:
                tipo = DESCONHECIDO
            comando.tipo = tipo
            escopo.definir(comando.nome, tipo, comando.mutavel, comando)
            return T_UNIT

        if isinstance(comando, DeclaracaoDesestruturacao):
            tipo_inic = self.inferir_expr(comando.inicializador, escopo, classe, funcao)
            componentes = self._componentes(tipo_inic, len(comando.nomes))
            comando.tipos_componentes = componentes
            for i, nome in enumerate(comando.nomes):
                tipo = (
                    self._mapear_tipo(comando.tipos[i])
                    if i < len(comando.tipos) and comando.tipos[i] is not None
                    else componentes[i]
                )
                escopo.definir(nome, tipo, comando.mutavel, comando)
            comando.tipo = T_UNIT
            return T_UNIT

        if isinstance(comando, ExpressaoComando):
            tipo = self.inferir_expr(comando.expressao, escopo, classe, funcao)
            comando.tipo = tipo
            return tipo

        if isinstance(comando, Atribuicao):
            tipo_alvo = self.inferir_expr(comando.alvo, escopo, classe, funcao)
            self.inferir_expr(comando.valor, escopo, classe, funcao, tipo_alvo)
            comando.tipo = T_UNIT
            return T_UNIT

        if isinstance(comando, Se):
            tipo_cond = self.inferir_expr(comando.condicao, escopo, classe, funcao)
            escopo_entao = Escopo(escopo)
            self._estreitar_condicao(comando.condicao, escopo_entao, positivo=True)
            tipo_entao = self.inferir_comando(comando.entao, escopo_entao, classe, funcao)
            tipo_senao = T_UNIT
            if comando.senao is not None:
                escopo_senao = Escopo(escopo)
                self._estreitar_condicao(comando.condicao, escopo_senao, positivo=False)
                tipo_senao = self.inferir_comando(comando.senao, escopo_senao, classe, funcao)
            comando.tipo = tipo_comum(tipo_entao, tipo_senao) if comando.senao is not None else T_UNIT
            return comando.tipo

        if isinstance(comando, Quando):
            tipo_sujeito = None
            if comando.sujeito is not None:
                tipo_sujeito = self.inferir_expr(comando.sujeito, escopo, classe, funcao)
            tipo_resultado = T_UNIT
            temos_valor = False
            tem_else = False
            for entrada in comando.entradas:
                if entrada.eh_else:
                    tem_else = True
                escopo_entrada = Escopo(escopo)
                self._estreitar_entrada_quando(comando, entrada, escopo_entrada, tipo_sujeito)
                for condicao in entrada.condicoes:
                    if condicao.tipo == "valor":
                        self.inferir_expr(condicao.valor, escopo, classe, funcao, tipo_sujeito)
                    elif condicao.tipo in {"em", "nao_em"}:
                        self.inferir_expr(condicao.valor, escopo, classe, funcao)
                    elif condicao.tipo in {"eh", "nao_eh"}:
                        condicao.tipo_mapeado = self._mapear_tipo(condicao.valor)
                tipo_corpo = self.inferir_comando(entrada.corpo, escopo_entrada, classe, funcao)
                entrada.tipo = tipo_corpo
                if not temos_valor:
                    tipo_resultado = tipo_corpo
                    temos_valor = True
                else:
                    tipo_resultado = tipo_comum(tipo_resultado, tipo_corpo)
            if not tem_else and tipo_sujeito is not None:
                # when sem else pode ser usado como comando; como expressão,
                # Kotlin exige exaustividade. Mantemos o tipo comum.
                pass
            comando.tipo = tipo_resultado if temos_valor else T_UNIT
            return comando.tipo

        if isinstance(comando, Enquanto):
            self.inferir_expr(comando.condicao, escopo, classe, funcao)
            self.inferir_comando(comando.corpo, Escopo(escopo), classe, funcao)
            comando.tipo = T_UNIT
            return T_UNIT

        if isinstance(comando, FacaEnquanto):
            self.inferir_comando(comando.corpo, Escopo(escopo), classe, funcao)
            self.inferir_expr(comando.condicao, escopo, classe, funcao)
            comando.tipo = T_UNIT
            return T_UNIT

        if isinstance(comando, Para):
            tipo_iter = self.inferir_expr(comando.iteravel, escopo, classe, funcao)
            info = self._analisar_iteravel(comando, tipo_iter)
            comando.info_laco = info
            escopo_laco = Escopo(escopo)
            if len(comando.nomes) == 1:
                escopo_laco.definir(comando.nomes[0], info.tipo_elemento, False, comando)
            elif len(comando.nomes) == 2:
                escopo_laco.definir(comando.nomes[0], info.tipo_chave, False, comando)
                escopo_laco.definir(comando.nomes[1], info.tipo_valor, False, comando)
            self.inferir_comando(comando.corpo, escopo_laco, classe, funcao)
            comando.tipo = T_UNIT
            return T_UNIT

        if isinstance(comando, Retorne):
            if comando.expressao is not None:
                esperado = None
                if funcao is not None and not funcao.retorno.eh_desconhecido:
                    esperado = funcao.retorno
                tipo = self.inferir_expr(comando.expressao, escopo, classe, funcao, esperado)
                self.tipos_retorno.append(tipo)
                comando.tipo = tipo
                return tipo
            self.tipos_retorno.append(T_UNIT)
            comando.tipo = T_UNIT
            return T_UNIT

        if isinstance(comando, (Quebre, Continue)):
            comando.tipo = T_NOTHING
            return T_NOTHING

        if isinstance(comando, Lance):
            self.inferir_expr(comando.expressao, escopo, classe, funcao)
            comando.tipo = T_NOTHING
            return T_NOTHING

        if isinstance(comando, Tente):
            tipo_corpo = self.inferir_comando(comando.corpo, Escopo(escopo), classe, funcao)
            tipos = [tipo_corpo]
            for captura in comando.capturas:
                tipo_exc = self._mapear_tipo(captura.tipo)
                escopo_captura = Escopo(escopo)
                escopo_captura.definir(captura.nome, tipo_exc, False, captura)
                tipos.append(self.inferir_comando(captura.corpo, escopo_captura, classe, funcao))
            if comando.finalmente is not None:
                self.inferir_comando(comando.finalmente, Escopo(escopo), classe, funcao)
            resultado = tipos[0]
            for t in tipos[1:]:
                resultado = tipo_comum(resultado, t)
            comando.tipo = resultado
            return resultado

        if isinstance(comando, ComandoRotulado):
            tipo = self.inferir_comando(comando.comando, escopo, classe, funcao)
            comando.tipo = tipo
            return tipo

        if isinstance(comando, DeclaracaoFuncao):
            info = self._info_funcao(comando, classe)
            escopo.definir(comando.nome, tipo_funcao(
                [p.tipo for p in info.parametros], info.retorno
            ), origem=info)
            comando.tipo = T_UNIT
            return T_UNIT

        if isinstance(comando, ComandoVazio):
            comando.tipo = T_UNIT
            return T_UNIT

        # Nós de declaração usados como comando
        if isinstance(comando, (ConstrutorSecundario, BlocoInit)):
            comando.tipo = T_UNIT
            return T_UNIT

        comando.tipo = T_UNIT
        return T_UNIT

    def _componentes(self, tipo: Tipo, quantidade: int) -> list[Tipo]:
        if tipo.nome in {"Pair", "PairKt"}:
            base = [tipo.args[0] if tipo.args else DESCONHECIDO,
                    tipo.args[1] if len(tipo.args) > 1 else DESCONHECIDO]
            return (base + [DESCONHECIDO] * quantidade)[:quantidade]
        if tipo.nome == "Indexed":
            base = [T_INT, tipo.args[0] if tipo.args else DESCONHECIDO]
            return (base + [DESCONHECIDO] * quantidade)[:quantidade]
        if tipo.eh_mapa:
            if quantidade == 2:
                return [tipo.chave(), tipo.valor()]
            return [Tipo("Entry", (tipo.chave(), tipo.valor()))]
        if tipo.eh_classe_usuario:
            classe = self.info.classes.get(tipo.classe or "")
            if classe:
                resultado = []
                for i in range(1, quantidade + 1):
                    metodo = classe.buscar_metodo(f"component{i}", 0, self.info)
                    resultado.append(metodo.retorno if metodo else DESCONHECIDO)
                return resultado
        if tipo.eh_lista or tipo.eh_array or tipo.eh_range:
            return [tipo.elemento()] + [DESCONHECIDO] * (quantidade - 1)
        return [DESCONHECIDO] * quantidade

    def _analisar_iteravel(self, comando: Para, tipo_iter: Tipo) -> InfoLaco:
        # Range
        if tipo_iter.eh_range:
            elemento = tipo_iter.elemento()
            return InfoLaco("range", tipo_elemento=elemento, tipo_indice=elemento)
        # withIndex() ou lista de Indexed
        if tipo_iter.nome == "List" and tipo_iter.args and tipo_iter.args[0].nome == "Indexed":
            interno = tipo_iter.args[0].args[0] if tipo_iter.args[0].args else DESCONHECIDO
            return InfoLaco("colecao", tipo_elemento=interno, tipo_chave=T_INT, tipo_valor=interno)
        if tipo_iter.eh_mapa:
            return InfoLaco(
                "mapa",
                tipo_elemento=Tipo("Entry", (tipo_iter.chave(), tipo_iter.valor())),
                tipo_chave=tipo_iter.chave(),
                tipo_valor=tipo_iter.valor(),
            )
        if tipo_iter.eh_lista or tipo_iter.nome in {"Set", "MutableSet"} or tipo_iter.eh_array or tipo_iter.eh_texto:
            elemento = T_CHAR if tipo_iter.eh_texto else tipo_iter.elemento()
            return InfoLaco("colecao", tipo_elemento=elemento, tipo_valor=elemento)
        # withIndex chamado diretamente: o tipo da chamada já foi inferido
        if isinstance(comando.iteravel, Chamada):
            info = getattr(comando.iteravel, "info_chamada", None)
            if info and info.nome_builtin == "withIndex":
                elemento = DESCONHECIDO
                if info.tipo_receptor is not None:
                    elemento = info.tipo_receptor.elemento()
                return InfoLaco("colecao", tipo_elemento=elemento, tipo_chave=T_INT, tipo_valor=elemento)
        if tipo_iter.nome == "Indexed":
            elemento = tipo_iter.args[0] if tipo_iter.args else DESCONHECIDO
            return InfoLaco("colecao", tipo_elemento=elemento, tipo_chave=T_INT, tipo_valor=elemento)
        return InfoLaco("desconhecida", tipo_elemento=DESCONHECIDO)

    # ----------------------------------------------------------- estreitamento
    def _estreitar_condicao(self, condicao: No, escopo: Escopo, positivo: bool) -> None:
        if isinstance(condicao, Binario):
            if condicao.operador in {"==", "!="}:
                if self._eh_nulo(condicao.direita) and isinstance(condicao.esquerda, Identificador):
                    negado = (condicao.operador == "!=") == positivo
                    self._estreitar_identificador(condicao.esquerda, escopo, anulavel=not negado)
                    return
                if self._eh_nulo(condicao.esquerda) and isinstance(condicao.direita, Identificador):
                    negado = (condicao.operador == "!=") == positivo
                    self._estreitar_identificador(condicao.direita, escopo, anulavel=not negado)
                    return
            if condicao.operador == "is" and isinstance(condicao.esquerda, Identificador):
                if positivo:
                    self._estreitar_identificador(condicao.esquerda, escopo, tipo=getattr(condicao, "tipo_direita", None))
                else:
                    self._estreitar_identificador(condicao.esquerda, escopo, anulavel=False)
                return
            if condicao.operador == "!is" and isinstance(condicao.esquerda, Identificador):
                if not positivo:
                    self._estreitar_identificador(condicao.esquerda, escopo, tipo=getattr(condicao, "tipo_direita", None))
                else:
                    self._estreitar_identificador(condicao.esquerda, escopo, anulavel=False)
                return
            if condicao.operador == "&&" and positivo:
                self._estreitar_condicao(condicao.esquerda, escopo, True)
                self._estreitar_condicao(condicao.direita, escopo, True)
                return
            if condicao.operador == "||" and not positivo:
                self._estreitar_condicao(condicao.esquerda, escopo, False)
                self._estreitar_condicao(condicao.direita, escopo, False)
                return
        if isinstance(condicao, Identificador) and positivo:
            simbolo = escopo.buscar(condicao.nome)
            if simbolo and simbolo.tipo.anulavel:
                escopo.definir(
                    condicao.nome,
                    simbolo.tipo.sem_anulavel(),
                    simbolo.mutavel,
                    simbolo.origem,
                    tipo_original=simbolo.tipo,
                )

    def _estreitar_entrada_quando(
        self,
        quando: Quando,
        entrada: EntradaQuando,
        escopo: Escopo,
        tipo_sujeito: Tipo | None,
    ) -> None:
        if not isinstance(quando.sujeito, Identificador) or tipo_sujeito is None:
            return
        if entrada.eh_else:
            return
        alvo: Tipo | None = None
        seguro = False
        for condicao in entrada.condicoes:
            if condicao.tipo == "eh":
                alvo = getattr(condicao, "tipo_mapeado", None) or self._mapear_tipo(condicao.valor)
                seguro = True
            elif condicao.tipo == "nao_eh":
                seguro = True
        if alvo is not None:
            escopo.definir(
                quando.sujeito.nome,
                alvo,
                False,
                None,
                tipo_original=tipo_sujeito,
            )
        elif seguro:
            escopo.definir(
                quando.sujeito.nome,
                tipo_sujeito.sem_anulavel(),
                False,
                None,
                tipo_original=tipo_sujeito,
            )

    def _estreitar_identificador(
        self,
        identificador: Identificador,
        escopo: Escopo,
        tipo: Tipo | None = None,
        anulavel: bool | None = None,
    ) -> None:
        simbolo = escopo.buscar(identificador.nome)
        if simbolo is None:
            return
        novo_tipo = tipo if tipo is not None else simbolo.tipo
        if anulavel is not None:
            novo_tipo = novo_tipo.com_anulavel(anulavel)
        escopo.definir(
            identificador.nome,
            novo_tipo,
            simbolo.mutavel,
            simbolo.origem,
            tipo_original=simbolo.tipo,
        )

    def _eh_nulo(self, no: No) -> bool:
        return isinstance(no, Literal) and no.tipo_literal == "Null"

    # -------------------------------------------------------------- expressões
    def inferir_expr(
        self,
        expr: No,
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
        esperado: Tipo | None = None,
    ) -> Tipo:
        tipo = DESCONHECIDO

        if isinstance(expr, Literal):
            mapa = {
                "Int": T_INT,
                "Long": T_LONG,
                "Float": T_FLOAT,
                "Double": T_DOUBLE,
                "Boolean": T_BOOLEAN,
                "Char": T_CHAR,
                "String": T_STRING,
                "Null": T_NULL,
            }
            tipo = mapa.get(expr.tipo_literal, DESCONHECIDO)

        elif isinstance(expr, TextoInterpolado):
            for parte in expr.partes:
                if not isinstance(parte, ParteTexto):
                    self.inferir_expr(parte, escopo, classe, funcao)
            tipo = T_STRING

        elif isinstance(expr, Identificador):
            simbolo = escopo.buscar(expr.nome)
            if simbolo is not None:
                expr.info_simbolo = simbolo
                tipo = simbolo.tipo
            elif expr.nome in self.info.classes:
                tipo = Tipo("ClasseRef", classe=expr.nome)
            elif expr.nome in NOMES_JAVA_CONHECIDOS:
                tipo = Tipo("ClasseRef", classe=expr.nome)
            elif expr.nome in self.info.funcoes:
                opcoes = self.info.funcoes[expr.nome]
                if len(opcoes) == 1:
                    f = opcoes[0]
                    tipo = tipo_funcao([p.tipo for p in f.parametros], self._garantir_retorno(f))
                else:
                    tipo = DESCONHECIDO
            elif expr.nome in self.info.aliases:
                tipo = self._mapear_tipo(self.info.aliases[expr.nome])
            else:
                tipo = DESCONHECIDO

        elif isinstance(expr, Este):
            tipo = Tipo(classe.nome, classe=classe.nome) if classe else T_ANY

        elif isinstance(expr, Super):
            tipo = self._tipo_super(classe) if classe else T_ANY

        elif isinstance(expr, Binario):
            tipo = self._inferir_binario(expr, escopo, classe, funcao)

        elif isinstance(expr, Unario):
            tipo_op = self.inferir_expr(expr.operando, escopo, classe, funcao)
            if expr.operador == "!":
                tipo = T_BOOLEAN
            elif expr.operador == "-":
                operador = self._operador_usuario(tipo_op, "unaryMinus", 0)
                if operador:
                    expr.info_binario = InfoBinario("operador", "unaryMinus", self._garantir_retorno(operador))
                    tipo = self._garantir_retorno(operador)
                else:
                    tipo = tipo_op
            else:
                tipo = tipo_op

        elif isinstance(expr, Chamada):
            tipo = self._inferir_chamada(expr, escopo, classe, funcao, esperado)

        elif isinstance(expr, AcessoMembro):
            tipo = self._inferir_acesso_membro(expr, escopo, classe, funcao)

        elif isinstance(expr, Indexacao):
            tipo = self._inferir_indexacao(expr, escopo, classe, funcao)

        elif isinstance(expr, NaoNulo):
            tipo_base = self.inferir_expr(expr.expressao, escopo, classe, funcao)
            tipo = tipo_base.sem_anulavel()

        elif isinstance(expr, ConversaoAs):
            self.inferir_expr(expr.expressao, escopo, classe, funcao)
            tipo = self._mapear_tipo(expr.tipo)
            if expr.seguro:
                tipo = tipo.com_anulavel()

        elif isinstance(expr, Elvis):
            tipo_esq = self.inferir_expr(expr.esquerda, escopo, classe, funcao)
            tipo_dir = self.inferir_expr(expr.direita, escopo, classe, funcao, tipo_esq.sem_anulavel())
            tipo = tipo_comum(tipo_esq, tipo_dir).sem_anulavel()

        elif isinstance(expr, Lambda):
            tipo = self._inferir_lambda(expr, escopo, classe, funcao, esperado)

        elif isinstance(expr, Se):
            tipo = self.inferir_comando(expr, escopo, classe, funcao)

        elif isinstance(expr, Quando):
            tipo = self.inferir_comando(expr, escopo, classe, funcao)

        elif isinstance(expr, Tente):
            tipo = self.inferir_comando(expr, escopo, classe, funcao)

        elif isinstance(expr, ReferenciaClasse):
            self.inferir_expr(expr.expressao, escopo, classe, funcao)
            tipo = Tipo("ClassRef")

        elif isinstance(expr, Infixo):
            tipo = self._inferir_infixo(expr, escopo, classe, funcao)

        expr.tipo = tipo
        return tipo

    def _eh_excecao(self, classe: InfoClasse, visitados: set[str] | None = None) -> bool:
        visitados = visitados or set()
        if classe.nome in visitados:
            return False
        visitados.add(classe.nome)
        if classe.nome.endswith(("Exception", "Error")) or classe.nome in {"Throwable"}:
            return True
        for supertipo in classe.supertipos:
            nome = supertipo.tipo.nome.split(".")[-1]
            if nome in {"Exception", "RuntimeException", "Throwable", "Error"} or nome.endswith("Exception"):
                return True
            alvo = self.info.classes.get(nome)
            if alvo and self._eh_excecao(alvo, visitados):
                return True
        return False

    def _tipo_super(self, classe: InfoClasse) -> Tipo:
        for supertipo in classe.supertipos:
            alvo = self.info.classes.get(supertipo.tipo.nome.split(".")[-1])
            if alvo and not alvo.eh_interface:
                return Tipo(alvo.nome, classe=alvo.nome)
        return T_ANY

    def _inferir_binario(
        self, expr: Binario, escopo: Escopo, classe: InfoClasse | None, funcao: InfoFuncao | None
    ) -> Tipo:
        op = expr.operador

        if op in {"is", "!is"}:
            self.inferir_expr(expr.esquerda, escopo, classe, funcao)
            expr.tipo_direita = self._mapear_tipo(expr.direita)
            return T_BOOLEAN

        if op in {"in", "!in"}:
            self.inferir_expr(expr.esquerda, escopo, classe, funcao)
            tipo_dir = self.inferir_expr(expr.direita, escopo, classe, funcao)
            if tipo_dir.eh_classe_usuario:
                metodo = self._operador_usuario(tipo_dir, "contains", 1)
                expr.info_binario = InfoBinario("contains", "contains", T_BOOLEAN)
                if metodo:
                    expr.info_binario.metodo = "contains"
            else:
                expr.info_binario = InfoBinario("contains", None, T_BOOLEAN)
            return T_BOOLEAN

        if op in {"..", "..<"}:
            tipo_esq = self.inferir_expr(expr.esquerda, escopo, classe, funcao)
            tipo_dir = self.inferir_expr(expr.direita, escopo, classe, funcao, tipo_esq)
            comum = tipo_comum(tipo_esq, tipo_dir)
            expr.info_binario = InfoBinario("range", retorno=tipo_range(comum))
            return tipo_range(comum)

        tipo_esq = self.inferir_expr(expr.esquerda, escopo, classe, funcao)
        tipo_dir = self.inferir_expr(expr.direita, escopo, classe, funcao)

        if op in {"&&", "||", "==", "!=", "===", "!=="}:
            expr.info_binario = InfoBinario("nativo", retorno=T_BOOLEAN)
            return T_BOOLEAN

        if op in {"<", ">", "<=", ">="}:
            if tipo_esq.eh_classe_usuario:
                metodo = self._operador_usuario(tipo_esq, "compareTo", 1)
                if metodo:
                    expr.info_binario = InfoBinario("comparacao", "compareTo", T_BOOLEAN)
                    return T_BOOLEAN
            expr.info_binario = InfoBinario("comparacao", None, T_BOOLEAN)
            return T_BOOLEAN

        if op == "+":
            if tipo_esq.eh_texto or tipo_dir.eh_texto:
                expr.info_binario = InfoBinario("texto", retorno=T_STRING)
                return T_STRING
            operador = self._operador_usuario(tipo_esq, "plus", 1)
            if operador:
                retorno = self._garantir_retorno(operador)
                expr.info_binario = InfoBinario("operador", "plus", retorno)
                return retorno

        if op in {"-", "*", "/", "%"}:
            nomes = {"-": "minus", "*": "times", "/": "div", "%": "rem"}
            operador = self._operador_usuario(tipo_esq, nomes[op], 1)
            if operador:
                retorno = self._garantir_retorno(operador)
                expr.info_binario = InfoBinario("operador", nomes[op], retorno)
                return retorno
            expr.info_binario = InfoBinario("nativo", retorno=tipo_comum(tipo_esq, tipo_dir))
            return tipo_comum(tipo_esq, tipo_dir)

        expr.info_binario = InfoBinario("nativo", retorno=tipo_comum(tipo_esq, tipo_dir))
        return tipo_comum(tipo_esq, tipo_dir)

    def _inferir_infixo(
        self, expr: Infixo, escopo: Escopo, classe: InfoClasse | None, funcao: InfoFuncao | None
    ) -> Tipo:
        tipo_esq = self.inferir_expr(expr.esquerda, escopo, classe, funcao)
        tipo_dir = self.inferir_expr(expr.direita, escopo, classe, funcao)
        if expr.nome == "to":
            return Tipo("Pair", (tipo_esq, tipo_dir))
        if expr.nome == "until":
            return tipo_range(tipo_comum(tipo_esq, tipo_dir))
        if expr.nome == "downTo":
            return tipo_range(tipo_comum(tipo_esq, tipo_dir))
        if expr.nome == "step":
            expr.passo = expr.direita
            return tipo_esq
        return tipo_esq

    def _operador_usuario(self, tipo: Tipo, nome: str, n_args: int) -> InfoFuncao | None:
        if not tipo.eh_classe_usuario:
            return None
        classe = self.info.classes.get(tipo.classe or "")
        if classe is None:
            return None
        return classe.buscar_metodo(nome, n_args, self.info)

    # -------------------------------------------------------------- lambdas
    def _inferir_lambda(
        self,
        expr: Lambda,
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
        esperado: Tipo | None,
    ) -> Tipo:
        params_esperados: tuple[Tipo, ...] = ()
        if esperado is not None and esperado.eh_funcao:
            params_esperados = esperado.parametros_funcao()

        escopo_lambda = Escopo(escopo)
        tipos_param: list[Tipo] = []

        if expr.parametros:
            for i, parametro in enumerate(expr.parametros):
                if parametro.tipo is not None:
                    tipo = self._mapear_tipo(parametro.tipo)
                elif i < len(params_esperados):
                    tipo = params_esperados[i]
                else:
                    tipo = DESCONHECIDO
                tipos_param.append(tipo)
                escopo_lambda.definir(parametro.nome, tipo, False, parametro)
            expr.tipos_parametros = tipos_param
        else:
            # lambda sem parâmetros explícitos: usa 'it' quando esperado tem 1
            if len(params_esperados) == 1:
                tipo_it = params_esperados[0]
                escopo_lambda.definir("it", tipo_it, False, None)
                expr.parametro_implicito = tipo_it
                tipos_param = [tipo_it]
            elif len(params_esperados) > 1:
                # destructuring implícita não suportada; mantém desconhecido
                for i, tipo in enumerate(params_esperados):
                    escopo_lambda.definir(f"it{i}", tipo, False, None)
                tipos_param = list(params_esperados)

        tipo_corpo = self.inferir_comando(expr.corpo, escopo_lambda, classe, funcao)
        expr.tipo_corpo = tipo_corpo
        retorno = esperado.retorno_funcao() if esperado is not None and esperado.eh_funcao else tipo_corpo
        if retorno.eh_desconhecido:
            retorno = tipo_corpo
        return tipo_funcao(tipos_param, retorno)

    # ------------------------------------------------------------- chamadas
    def _inferir_chamada(
        self,
        expr: Chamada,
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
        esperado: Tipo | None,
    ) -> Tipo:
        callee = expr.funcao
        argumentos = expr.argumentos

        if isinstance(callee, Identificador):
            return self._chamada_identificador(
                expr, callee, argumentos, escopo, classe, funcao, esperado
            )

        if isinstance(callee, AcessoMembro):
            return self._chamada_membro(expr, callee, argumentos, escopo, classe, funcao)

        tipo_callee = self.inferir_expr(callee, escopo, classe, funcao)
        if tipo_callee.eh_funcao:
            params = tipo_callee.parametros_funcao()
            for i, arg in enumerate(argumentos):
                tipo_esperado = params[i] if i < len(params) else None
                self.inferir_expr(arg.valor, escopo, classe, funcao, tipo_esperado)
            info = InfoChamada(
                "funcao_valor",
                "<função>",
                retorno=tipo_callee.retorno_funcao(),
            )
            expr.info_chamada = info
            return info.retorno

        for arg in argumentos:
            self.inferir_expr(arg.valor, escopo, classe, funcao)
        info = InfoChamada("desconhecida", "<expressão>", retorno=DESCONHECIDO)
        expr.info_chamada = info
        return DESCONHECIDO

    def _chamada_identificador(
        self,
        expr: Chamada,
        callee: Identificador,
        argumentos: list[Argumento],
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
        esperado: Tipo | None = None,
    ) -> Tipo:
        nome = callee.nome
        simbolo = escopo.buscar(nome)
        if simbolo is not None:
            callee.info_simbolo = simbolo
            callee.tipo = simbolo.tipo

        # 1) variável de tipo função
        if simbolo is not None and simbolo.tipo.eh_funcao:
            params = simbolo.tipo.parametros_funcao()
            for i, arg in enumerate(argumentos):
                esperado = params[i] if i < len(params) else None
                self.inferir_expr(arg.valor, escopo, classe, funcao, esperado)
            info = InfoChamada("funcao_valor", nome, retorno=simbolo.tipo.retorno_funcao())
            expr.info_chamada = info
            return info.retorno

        # 2) função local
        if simbolo is not None and isinstance(simbolo.origem, InfoFuncao):
            info_funcao = simbolo.origem
            ordenados = self._aplicar_parametros(expr, info_funcao, argumentos, escopo, classe, funcao)
            info = InfoChamada(
                "topo",
                nome,
                retorno=self._garantir_retorno(info_funcao),
                funcao=info_funcao,
                argumentos_ordenados=ordenados,
            )
            expr.info_chamada = info
            return info.retorno

        # 3) método da classe atual (membros têm prioridade sobre funções de topo)
        if classe is not None:
            metodo = classe.buscar_metodo(nome, len(argumentos), self.info)
            if metodo is not None:
                return self._concluir_chamada_funcao(
                    expr, metodo, argumentos, escopo, classe, funcao, "metodo", None
                )

        # 4) função de topo
        if nome in self.info.funcoes:
            info_funcao = self._escolher_funcao(self.info.funcoes[nome], argumentos)
            if info_funcao is not None:
                return self._concluir_chamada_funcao(
                    expr, info_funcao, argumentos, escopo, classe, funcao, "topo", None
                )

        # 5) construtor de classe do usuário
        if nome in self.info.classes:
            return self._chamada_construtor(expr, nome, argumentos, escopo, classe, funcao)

        # 6) funções embutidas
        if nome in BUILTINS_TOPO:
            return self._chamada_builtin(
                expr, nome, callee, argumentos, escopo, classe, funcao, esperado
            )

        # 7) construtor/estático de classe Java conhecida
        if nome in NOMES_JAVA_CONHECIDOS or (nome[:1].isupper() and nome not in self.info.funcoes):
            for arg in argumentos:
                self.inferir_expr(arg.valor, escopo, classe, funcao)
            tipos_explicitos = [
                self._mapear_tipo(t) for t in getattr(callee, "argumentos_tipo", [])
            ]
            if nome == "String":
                retorno = T_STRING
            elif nome in {"IntArray", "LongArray", "DoubleArray", "FloatArray", "BooleanArray", "CharArray"}:
                retorno = Tipo(nome)
            elif nome in PRIMITIVOS:
                retorno = PRIMITIVOS[nome]
            elif tipos_explicitos:
                retorno = Tipo(nome, tuple(tipos_explicitos))
            else:
                retorno = Tipo(nome)
            info = InfoChamada("construtor", nome, retorno=retorno)
            expr.info_chamada = info
            return retorno

        # 8) desconhecida
        for arg in argumentos:
            self.inferir_expr(arg.valor, escopo, classe, funcao)
        info = InfoChamada("desconhecida", nome, retorno=DESCONHECIDO)
        expr.info_chamada = info
        return DESCONHECIDO

    def _concluir_chamada_funcao(
        self,
        expr: Chamada,
        info_funcao: InfoFuncao,
        argumentos: list[Argumento],
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
        genero: str,
        receptor: No | None,
    ) -> Tipo:
        ordenados = self._aplicar_parametros(expr, info_funcao, argumentos, escopo, classe, funcao)
        retorno = self._garantir_retorno(info_funcao)
        info = InfoChamada(
            genero,
            info_funcao.nome,
            retorno=retorno,
            funcao=info_funcao,
            argumentos_ordenados=ordenados,
            receptor=receptor,
        )
        expr.info_chamada = info
        return retorno

    def _chamada_construtor(
        self,
        expr: Chamada,
        nome: str,
        argumentos: list[Argumento],
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
    ) -> Tipo:
        info_classe = self.info.classes[nome]
        if info_classe.construtores:
            construtor = None
            for candidato in info_classe.construtores:
                if candidato.aceita_quantidade(len(argumentos)):
                    construtor = candidato
                    break
            if construtor is None:
                construtor = info_classe.construtores[0]
            ordenados = self._aplicar_parametros(expr, construtor, argumentos, escopo, classe, funcao)
        else:
            ordenados = argumentos
            for arg in argumentos:
                self.inferir_expr(arg.valor, escopo, classe, funcao)
        retorno = Tipo(nome, classe=nome)
        info = InfoChamada(
            "construtor",
            nome,
            retorno=retorno,
            classe=info_classe,
            argumentos_ordenados=ordenados,
        )
        expr.info_chamada = info
        return retorno

    def _chamada_java_estatica(
        self,
        expr: Chamada,
        nome_classe: str,
        nome: str,
        argumentos: list[Argumento],
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
    ) -> Tipo:
        if nome_classe == "System":
            retorno = {
                "currentTimeMillis": T_LONG,
                "nanoTime": T_LONG,
                "exit": T_UNIT,
                "getenv": T_STRING_NULL,
                "getProperty": T_STRING_NULL,
                "arraycopy": T_UNIT,
            }.get(nome, DESCONHECIDO)
        elif nome_classe == "Math":
            retorno = {
                "abs": T_DOUBLE,
                "max": T_DOUBLE,
                "min": T_DOUBLE,
                "pow": T_DOUBLE,
                "sqrt": T_DOUBLE,
                "random": T_DOUBLE,
                "round": T_LONG,
                "floor": T_DOUBLE,
                "ceil": T_DOUBLE,
            }.get(nome, T_DOUBLE)
        elif nome_classe == "Integer":
            retorno = {
                "parseInt": T_INT,
                "valueOf": T_INT,
                "toString": T_STRING,
                "toBinaryString": T_STRING,
                "toHexString": T_STRING,
                "compare": T_INT,
                "max": T_INT,
                "min": T_INT,
                "sum": T_INT,
            }.get(nome, DESCONHECIDO)
        elif nome_classe == "Long":
            retorno = {"parseLong": T_LONG, "valueOf": T_LONG, "toString": T_STRING, "compare": T_INT}.get(nome, DESCONHECIDO)
        elif nome_classe == "Double":
            retorno = {"parseDouble": T_DOUBLE, "valueOf": T_DOUBLE, "toString": T_STRING}.get(nome, DESCONHECIDO)
        elif nome_classe == "String":
            retorno = {
                "format": T_STRING,
                "valueOf": T_STRING,
                "join": T_STRING,
                "copyValueOf": T_STRING,
            }.get(nome, DESCONHECIDO)
        elif nome_classe == "Character":
            retorno = {"isDigit": T_BOOLEAN, "isLetter": T_BOOLEAN, "toUpperCase": T_CHAR, "toLowerCase": T_CHAR}.get(nome, DESCONHECIDO)
        elif nome_classe == "Thread":
            retorno = {"sleep": T_UNIT, "currentThread": Tipo("Thread")}.get(nome, DESCONHECIDO)
        elif nome_classe == "Arrays":
            retorno = {"asList": tipo_lista(DESCONHECIDO), "sort": T_UNIT, "toString": T_STRING}.get(nome, DESCONHECIDO)
        elif nome_classe == "Collections":
            retorno = {"sort": T_UNIT, "reverse": T_UNIT, "unmodifiableList": tipo_lista(DESCONHECIDO)}.get(nome, DESCONHECIDO)
        elif nome_classe == "AtomicInteger":
            retorno = {
                "incrementAndGet": T_INT,
                "decrementAndGet": T_INT,
                "getAndIncrement": T_INT,
                "addAndGet": T_INT,
                "get": T_INT,
                "set": T_UNIT,
            }.get(nome, DESCONHECIDO)
        else:
            retorno = DESCONHECIDO

        for arg in argumentos:
            self.inferir_expr(arg.valor, escopo, classe, funcao)
        info = InfoChamada("estatica", f"{nome_classe}.{nome}", retorno=retorno)
        expr.info_chamada = info
        return retorno

    def _chamada_membro(
        self,
        expr: Chamada,
        callee: AcessoMembro,
        argumentos: list[Argumento],
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
    ) -> Tipo:
        tipo_rec = self.inferir_expr(callee.objeto, escopo, classe, funcao)
        nome = callee.nome

        if tipo_rec.nome == "ClasseRef":
            nome_classe = tipo_rec.classe or ""
            info_classe = self.info.classes.get(nome_classe)
            if info_classe is not None:
                # construtor de classe aninhada: EventoCompilacao.ModuloConcluido(...)
                for aninhada in self.info.classes.values():
                    if aninhada.nome == nome and aninhada.pai == nome_classe:
                        return self._chamada_construtor(
                            expr, nome, argumentos, escopo, classe, funcao
                        )
                metodo = info_classe.buscar_metodo(nome, len(argumentos), self.info)
                if metodo is not None:
                    tipo = self._concluir_chamada_funcao(
                        expr, metodo, argumentos, escopo, classe, funcao, "estatica", callee.objeto
                    )
                    expr.info_chamada.eh_seguro = callee.seguro
                    return tipo
                # método não encontrado: tenta membro companion/objeto
                for arg in argumentos:
                    self.inferir_expr(arg.valor, escopo, classe, funcao)
                info = InfoChamada(
                    "estatica",
                    f"{nome_classe}.{nome}",
                    retorno=DESCONHECIDO,
                    receptor=callee.objeto,
                    tipo_receptor=tipo_rec,
                )
                expr.info_chamada = info
                return DESCONHECIDO
            return self._chamada_java_estatica(expr, nome_classe, nome, argumentos, escopo, classe, funcao)

        if tipo_rec.eh_classe_usuario:
            info_classe = self.info.classes.get(tipo_rec.classe or "")
            if info_classe is not None:
                if info_classe.eh_data and nome == "copy" and "copy" not in info_classe.metodos:
                    props = list(info_classe.propriedades.values())
                    nomeados = {a.nome: a for a in argumentos if a.nome}
                    posicionais = [a for a in argumentos if not a.nome]
                    ordenados: list[Argumento] = []
                    indice_pos = 0
                    for prop in props:
                        if prop.nome in nomeados:
                            arg = nomeados.pop(prop.nome)
                        elif indice_pos < len(posicionais):
                            arg = posicionais[indice_pos]
                            indice_pos += 1
                        else:
                            acesso = AcessoMembro(callee.objeto, prop.nome)
                            acesso.posicionar(callee.linha, callee.coluna)
                            arg = Argumento(None, acesso)
                            arg.posicionar(callee.linha, callee.coluna)
                        self.inferir_expr(arg.valor, escopo, classe, funcao, prop.tipo)
                        ordenados.append(arg)
                    info = InfoChamada(
                        "metodo",
                        "copy",
                        retorno=Tipo(info_classe.nome, classe=info_classe.nome),
                        classe=info_classe,
                        argumentos_ordenados=ordenados,
                        receptor=callee.objeto,
                    )
                    expr.info_chamada = info
                    return info.retorno
                metodo = info_classe.buscar_metodo(nome, len(argumentos), self.info)
                if metodo is not None:
                    tipo = self._concluir_chamada_funcao(
                        expr, metodo, argumentos, escopo, classe, funcao, "metodo", callee.objeto
                    )
                    expr.info_chamada.eh_seguro = callee.seguro
                    return tipo

        if tipo_rec.eh_funcao and nome == "invoke":
            params = tipo_rec.parametros_funcao()
            for i, arg in enumerate(argumentos):
                esperado = params[i] if i < len(params) else None
                self.inferir_expr(arg.valor, escopo, classe, funcao, esperado)
            info = InfoChamada("funcao_valor", "invoke", retorno=tipo_rec.retorno_funcao())
            expr.info_chamada = info
            return info.retorno

        retorno = self._metodo_builtin(
            expr, tipo_rec, nome, codigo_callee=callee, argumentos=argumentos,
            escopo=escopo, classe=classe, funcao=funcao,
        )
        info = getattr(expr, "info_chamada", None)
        if info is None:
            info = InfoChamada(
                "metodo",
                nome,
                retorno=retorno,
                receptor=callee.objeto,
                tipo_receptor=tipo_rec,
            )
            expr.info_chamada = info
        info.eh_seguro = callee.seguro
        return retorno

    # ----------------------------------------------------- argumentos / overloads
    def _escolher_funcao(
        self, candidatos: list[InfoFuncao], argumentos: list[Argumento]
    ) -> InfoFuncao | None:
        if not candidatos:
            return None
        nomes = {a.nome for a in argumentos if a.nome}
        for candidato in candidatos:
            if not candidato.aceita_quantidade(len(argumentos)):
                continue
            nomes_params = {p.nome for p in candidato.parametros}
            if nomes and not nomes.issubset(nomes_params):
                continue
            return candidato
        return candidatos[0]

    def _aplicar_parametros(
        self,
        expr: Chamada,
        info_funcao: InfoFuncao,
        argumentos: list[Argumento],
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
    ) -> list[Argumento]:
        nomeados: dict[str, Argumento] = {}
        posicionais: list[Argumento] = []
        for arg in argumentos:
            if arg.nome:
                nomeados[arg.nome] = arg
            else:
                posicionais.append(arg)

        ordenados: list[Argumento] = []
        indice = 0
        for parametro in info_funcao.parametros:
            if parametro.vararg:
                while indice < len(posicionais):
                    arg = posicionais[indice]
                    indice += 1
                    self.inferir_expr(arg.valor, escopo, classe, funcao, parametro.tipo)
                    ordenados.append(arg)
                break

            arg: Argumento | None = None
            if parametro.nome in nomeados:
                arg = nomeados.pop(parametro.nome)
            elif indice < len(posicionais):
                arg = posicionais[indice]
                indice += 1
            elif parametro.valor_padrao is not None:
                arg = Argumento(None, parametro.valor_padrao)
                arg.posicionar(parametro.valor_padrao.linha, parametro.valor_padrao.coluna)
            else:
                raise ErroSemantico(
                    f"argumento obrigatório '{parametro.nome}' não fornecido na chamada de "
                    f"'{info_funcao.nome}'",
                    expr.linha,
                    expr.coluna,
                    self.programa_fonte(),
                )

            self.inferir_expr(arg.valor, escopo, classe, funcao, parametro.tipo)
            ordenados.append(arg)

        if nomeados:
            nome = next(iter(nomeados))
            raise ErroSemantico(
                f"argumento nomeado desconhecido '{nome}' na chamada de '{info_funcao.nome}'",
                expr.linha,
                expr.coluna,
                self.programa_fonte(),
            )
        while indice < len(posicionais):
            arg = posicionais[indice]
            indice += 1
            self.inferir_expr(arg.valor, escopo, classe, funcao)
            ordenados.append(arg)
        return ordenados

    def programa_fonte(self) -> str | None:
        return getattr(self.programa, "codigo_fonte", None)

    # ------------------------------------------------------- métodos embutidos
    def _metodo_builtin(
        self,
        expr: Chamada,
        tipo_rec: Tipo,
        nome: str,
        codigo_callee: AcessoMembro,
        argumentos: list[Argumento],
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
    ) -> Tipo:
        def inferir_todos(esperados: list[Tipo] | None = None) -> None:
            for i, arg in enumerate(argumentos):
                esperado = esperados[i] if esperados and i < len(esperados) else None
                self.inferir_expr(arg.valor, escopo, classe, funcao, esperado)

        def info(retorno: Tipo, builtin: str | None = None) -> Tipo:
            expr.info_chamada = InfoChamada(
                "builtin",
                nome,
                retorno=retorno,
                receptor=codigo_callee.objeto,
                nome_builtin=builtin or nome,
                tipo_receptor=tipo_rec,
            )
            return retorno

        if nome == "use" and argumentos:
            tipo_lambda = self.inferir_expr(
                argumentos[0].valor, escopo, classe, funcao,
                tipo_funcao([tipo_rec], DESCONHECIDO),
            )
            return info(tipo_lambda.retorno_funcao(), "use")

        if nome == "withLock" and argumentos:
            tipo_lambda = self.inferir_expr(
                argumentos[0].valor, escopo, classe, funcao,
                tipo_funcao([], DESCONHECIDO),
            )
            return info(tipo_lambda.retorno_funcao(), "withLock")

        # Métodos de classes Java usadas na programação concorrente/IO.
        metodos_java = {
            "AtomicInteger": {
                "get": T_INT, "incrementAndGet": T_INT, "decrementAndGet": T_INT,
                "getAndIncrement": T_INT, "addAndGet": T_INT, "getAndSet": T_INT,
                "set": T_UNIT, "compareAndSet": T_BOOLEAN,
            },
            "ReentrantLock": {
                "lock": T_UNIT, "unlock": T_UNIT, "tryLock": T_BOOLEAN,
                "isLocked": T_BOOLEAN,
            },
            "Thread": {
                "join": T_UNIT, "start": T_UNIT, "run": T_UNIT,
                "isAlive": T_BOOLEAN, "getName": T_STRING, "getId": T_LONG,
                "interrupt": T_UNIT, "sleep": T_UNIT,
            },
            "StringBuilder": {
                "append": Tipo("StringBuilder"), "toString": T_STRING,
                "length": T_INT, "reverse": Tipo("StringBuilder"),
            },
            "BufferedReader": {
                "readLine": T_STRING_NULL, "close": T_UNIT, "ready": T_BOOLEAN,
            },
            "LinkedBlockingQueue": {
                "put": T_UNIT, "take": T_ANY, "offer": T_BOOLEAN,
                "poll": T_ANY, "size": T_INT, "isEmpty": T_BOOLEAN,
            },
            "CountDownLatch": {
                "countDown": T_UNIT, "await": T_UNIT, "getCount": T_LONG,
            },
        }
        if tipo_rec.nome in metodos_java:
            inferir_todos()
            retorno = metodos_java[tipo_rec.nome].get(nome, DESCONHECIDO)
            if tipo_rec.nome == "LinkedBlockingQueue" and nome in {"take", "poll"}:
                retorno = tipo_rec.args[0] if tipo_rec.args else T_ANY
            return info(retorno, nome)

        elemento = tipo_rec.elemento()
        chave = tipo_rec.chave()
        valor = tipo_rec.valor()

        # ------------------------------------------------------------- texto
        if tipo_rec.eh_texto:
            if nome in METODOS_TEXTO_RETORNO:
                inferir_todos()
                return info(METODOS_TEXTO_RETORNO[nome], nome)
            if nome in {"get", "elementAt"}:
                inferir_todos([T_INT])
                return info(T_CHAR, "charAt")
            if nome == "plus":
                inferir_todos()
                return info(T_STRING, "plus")
            if nome in {"map", "mapIndexed", "flatMap"}:
                arg = argumentos[0] if argumentos else None
                if arg is None:
                    return info(tipo_lista(T_CHAR), nome)
                if nome == "map":
                    tipo_lambda = self.inferir_expr(
                        arg.valor, escopo, classe, funcao, tipo_funcao([T_CHAR], DESCONHECIDO)
                    )
                    return info(tipo_lista(tipo_lambda.retorno_funcao()), nome)
                if nome == "mapIndexed":
                    tipo_lambda = self.inferir_expr(
                        arg.valor, escopo, classe, funcao,
                        tipo_funcao([T_INT, T_CHAR], DESCONHECIDO),
                    )
                    return info(tipo_lista(tipo_lambda.retorno_funcao()), nome)
                tipo_lambda = self.inferir_expr(
                    arg.valor, escopo, classe, funcao,
                    tipo_funcao([T_CHAR], tipo_lista(DESCONHECIDO)),
                )
                return info(tipo_lista(tipo_lambda.retorno_funcao().elemento()), nome)
            if nome in {"filter", "filterNot"}:
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([T_CHAR], T_BOOLEAN),
                    )
                return info(tipo_lista(T_CHAR), nome)
            if nome == "forEach":
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([T_CHAR], T_UNIT),
                    )
                return info(T_UNIT, nome)
            if nome in {"any", "all", "none"}:
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([T_CHAR], T_BOOLEAN),
                    )
                return info(T_BOOLEAN, nome)
            inferir_todos()
            return info(DESCONHECIDO, nome)

        # ------------------------------------------------------------ números
        if tipo_rec.eh_numerico or tipo_rec.nome == "Char":
            if tipo_rec.nome == "Char":
                mapa_char = {
                    "code": T_INT,
                    "digitToInt": T_INT,
                    "uppercase": T_STRING,
                    "lowercase": T_STRING,
                    "toString": T_STRING,
                    "isDigit": T_BOOLEAN,
                    "isLetter": T_BOOLEAN,
                    "isWhitespace": T_BOOLEAN,
                    "isUpperCase": T_BOOLEAN,
                    "isLowerCase": T_BOOLEAN,
                    "compareTo": T_INT,
                    "equals": T_BOOLEAN,
                    "hashCode": T_INT,
                }
                if nome in mapa_char:
                    inferir_todos()
                    return info(mapa_char[nome], nome)
                if nome in {"plus", "minus"}:
                    inferir_todos([T_INT])
                    return info(T_CHAR, nome)
                inferir_todos()
                return info(DESCONHECIDO, nome)

            if nome == "repeat" and argumentos:
                self.inferir_expr(
                    argumentos[0].valor, escopo, classe, funcao,
                    tipo_funcao([T_INT], T_UNIT),
                )
                return info(T_UNIT, "repeatInt")
            if nome in METODOS_NUMERO_RETORNO:
                inferir_todos()
                retorno = METODOS_NUMERO_RETORNO[nome]
                if retorno.eh_desconhecido:
                    retorno = tipo_rec
                if nome == "rangeTo":
                    retorno = tipo_range(tipo_rec)
                return info(retorno, nome)
            if nome in {"equals", "compareTo"}:
                inferir_todos()
                return info(T_BOOLEAN if nome == "equals" else T_INT, nome)
            inferir_todos()
            return info(DESCONHECIDO, nome)

        # ---------------------------------------------------------- coleções
        if tipo_rec.eh_lista or tipo_rec.nome in {"Set", "MutableSet"} or tipo_rec.eh_array or tipo_rec.eh_range:
            if nome in {"size", "count"}:
                if argumentos and nome == "count":
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], T_BOOLEAN),
                    )
                else:
                    inferir_todos()
                return info(T_INT, nome)
            if nome in {"isEmpty", "isNotEmpty", "contains", "containsAll"}:
                inferir_todos([elemento] if nome == "contains" else None)
                return info(T_BOOLEAN, nome)
            if nome in {"get", "elementAt", "getOrNull"}:
                inferir_todos([T_INT])
                retorno = elemento.com_anulavel() if nome == "getOrNull" else elemento
                return info(retorno, nome)
            if nome in {"first", "last", "single", "random"}:
                inferir_todos()
                return info(elemento, nome)
            if nome in {"firstOrNull", "lastOrNull", "find", "findLast", "singleOrNull"}:
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], T_BOOLEAN),
                    )
                return info(elemento.com_anulavel(), nome)
            if nome in {"firstOrNull", "lastOrNull"}:
                inferir_todos()
                return info(elemento.com_anulavel(), nome)
            if nome in {"indexOf", "lastIndexOf"}:
                inferir_todos([elemento])
                return info(T_INT, nome)
            if nome == "indices":
                inferir_todos()
                return info(tipo_range(T_INT), nome)
            if nome in {"toList", "toMutableList", "sorted", "sortedDescending", "reversed", "distinct", "shuffled", "take", "drop"}:
                inferir_todos([T_INT] if nome in {"take", "drop"} else None)
                if nome == "toMutableList":
                    return info(tipo_lista(elemento, True), nome)
                return info(tipo_lista(elemento), nome)
            if nome == "toSet":
                inferir_todos()
                return info(Tipo("Set", (elemento,)), nome)
            if nome in {"joinToString", "joinTo"}:
                inferir_todos([T_STRING] if argumentos else None)
                return info(T_STRING, nome)
            if nome in {"sum", "average", "minOrNull", "maxOrNull", "min", "max"}:
                inferir_todos()
                if nome == "sum":
                    return info(T_LONG if elemento.nome == "Long" else (T_DOUBLE if elemento.nome in {"Float", "Double"} else T_INT), nome)
                if nome == "average":
                    return info(T_DOUBLE, nome)
                if nome in {"minOrNull", "maxOrNull"}:
                    return info(elemento.com_anulavel(), nome)
                return info(elemento, nome)
            if nome in {"map", "mapNotNull", "flatMap"}:
                if not argumentos:
                    return info(tipo_lista(DESCONHECIDO), nome)
                if nome == "flatMap":
                    tipo_lambda = self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], tipo_lista(DESCONHECIDO)),
                    )
                    return info(tipo_lista(tipo_lambda.retorno_funcao().elemento()), nome)
                tipo_lambda = self.inferir_expr(
                    argumentos[0].valor, escopo, classe, funcao,
                    tipo_funcao([elemento], DESCONHECIDO),
                )
                return info(tipo_lista(tipo_lambda.retorno_funcao()), nome)
            if nome == "mapIndexed":
                if not argumentos:
                    return info(tipo_lista(DESCONHECIDO), nome)
                tipo_lambda = self.inferir_expr(
                    argumentos[0].valor, escopo, classe, funcao,
                    tipo_funcao([T_INT, elemento], DESCONHECIDO),
                )
                return info(tipo_lista(tipo_lambda.retorno_funcao()), nome)
            if nome in {"filter", "filterNot", "filterNotNull"}:
                if nome != "filterNotNull" and argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], T_BOOLEAN),
                    )
                return info(tipo_lista(elemento), nome)
            if nome == "forEach":
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], T_UNIT),
                    )
                return info(T_UNIT, nome)
            if nome == "forEachIndexed":
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([T_INT, elemento], T_UNIT),
                    )
                return info(T_UNIT, nome)
            if nome == "fold":
                if len(argumentos) >= 2:
                    tipo_inicial = self.inferir_expr(argumentos[0].valor, escopo, classe, funcao)
                    self.inferir_expr(
                        argumentos[1].valor, escopo, classe, funcao,
                        tipo_funcao([tipo_inicial, elemento], tipo_inicial),
                    )
                    return info(tipo_inicial, nome)
                inferir_todos()
                return info(DESCONHECIDO, nome)
            if nome == "reduce":
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento, elemento], elemento),
                    )
                return info(elemento, nome)
            if nome in {"any", "all", "none"}:
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], T_BOOLEAN),
                    )
                return info(T_BOOLEAN, nome)
            if nome in {"sortedBy", "sortedByDescending"}:
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], DESCONHECIDO),
                    )
                return info(tipo_lista(elemento), nome)
            if nome == "groupBy":
                if argumentos:
                    tipo_lambda = self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], DESCONHECIDO),
                    )
                    return info(tipo_mapa(tipo_lambda.retorno_funcao(), tipo_lista(elemento)), nome)
                return info(tipo_mapa(DESCONHECIDO, tipo_lista(elemento)), nome)
            if nome in {"associateBy", "associateWith"}:
                if argumentos:
                    tipo_lambda = self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], DESCONHECIDO),
                    )
                    if nome == "associateBy":
                        return info(tipo_mapa(tipo_lambda.retorno_funcao(), elemento), nome)
                    return info(tipo_mapa(elemento, tipo_lambda.retorno_funcao()), nome)
                return info(tipo_mapa(DESCONHECIDO, elemento), nome)
            if nome == "withIndex":
                inferir_todos()
                return info(tipo_lista(Tipo("Indexed", (elemento,))), nome)
            if nome in {"add", "addAll", "remove", "removeAll", "retainAll"}:
                inferir_todos()
                return info(T_BOOLEAN, nome)
            if nome in {"removeAt", "set"}:
                inferir_todos([T_INT] if nome == "removeAt" else [T_INT, elemento])
                return info(elemento if nome == "removeAt" else T_UNIT, nome)
            if nome in {"clear", "sort", "reverse"}:
                inferir_todos()
                return info(T_UNIT, nome)
            if nome == "sumOf":
                if argumentos:
                    tipo_lambda = self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([elemento], DESCONHECIDO),
                    )
                    return info(tipo_lambda.retorno_funcao(), nome)
                return info(DESCONHECIDO, nome)
            if nome == "toString":
                inferir_todos()
                return info(T_STRING, nome)
            if nome == "equals":
                inferir_todos()
                return info(T_BOOLEAN, nome)
            if nome == "hashCode":
                inferir_todos()
                return info(T_INT, nome)
            inferir_todos()
            return info(DESCONHECIDO, nome)

        # --------------------------------------------------------------- mapa
        if tipo_rec.eh_mapa:
            if nome == "size":
                inferir_todos()
                return info(T_INT, nome)
            if nome in {"keys", "values", "entries"}:
                inferir_todos()
                if nome == "keys":
                    return info(Tipo("Set", (chave,)), nome)
                if nome == "values":
                    return info(Tipo("Collection", (valor,)), nome)
                return info(Tipo("Set", (Tipo("Entry", (chave, valor)),)), nome)
            if nome in {"get", "getOrNull", "getOrDefault"}:
                inferir_todos([chave, valor] if nome == "getOrDefault" else [chave])
                if nome == "getOrNull":
                    return info(valor.com_anulavel(), nome)
                return info(valor, nome)
            if nome in {"containsKey", "containsValue", "isEmpty", "isNotEmpty"}:
                inferir_todos()
                return info(T_BOOLEAN, nome)
            if nome == "put":
                inferir_todos([chave, valor])
                return info(valor, nome)
            if nome == "remove":
                inferir_todos([chave])
                return info(valor, nome)
            if nome == "toList":
                inferir_todos()
                return info(tipo_lista(Tipo("Pair", (chave, valor))), nome)
            if nome == "toMutableMap":
                inferir_todos()
                return info(tipo_mapa(chave, valor, True), nome)
            if nome == "forEach":
                if argumentos:
                    self.inferir_expr(
                        argumentos[0].valor, escopo, classe, funcao,
                        tipo_funcao([chave, valor], T_UNIT),
                    )
                return info(T_UNIT, nome)
            if nome in {"mapValues", "mapKeys"}:
                inferir_todos()
                return info(tipo_mapa(DESCONHECIDO, DESCONHECIDO), nome)
            inferir_todos()
            return info(DESCONHECIDO, nome)

        # ------------------------------------------------------ Pair / Triple
        if tipo_rec.nome == "Pair":
            if nome in {"first", "second"}:
                inferir_todos()
                indice = 0 if nome == "first" else 1
                return info(tipo_rec.args[indice] if len(tipo_rec.args) > indice else DESCONHECIDO)
            if nome == "toList":
                inferir_todos()
                return info(tipo_lista(T_ANY), nome)
        if tipo_rec.nome == "Triple":
            if nome in {"first", "second", "third"}:
                inferir_todos()
                indice = {"first": 0, "second": 1, "third": 2}[nome]
                return info(tipo_rec.args[indice] if len(tipo_rec.args) > indice else DESCONHECIDO)

        # ------------------------------------------------------------ diversos
        if nome == "toString":
            inferir_todos()
            return info(T_STRING, nome)
        if nome == "equals":
            inferir_todos()
            return info(T_BOOLEAN, nome)
        if nome == "hashCode":
            inferir_todos()
            return info(T_INT, nome)
        if nome == "compareTo":
            inferir_todos()
            return info(T_INT, nome)

        inferir_todos()
        return info(DESCONHECIDO, nome)

    # -------------------------------------------------------- funções embutidas
    def _chamada_builtin(
        self,
        expr: Chamada,
        nome: str,
        callee: Identificador,
        argumentos: list[Argumento],
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
        esperado: Tipo | None = None,
    ) -> Tipo:
        tipos_explicitos = [
            self._mapear_tipo(t) for t in getattr(callee, "argumentos_tipo", [])
        ]

        def inferir_todos(esperados: list[Tipo] | None = None) -> list[Tipo]:
            tipos = []
            for i, arg in enumerate(argumentos):
                esperado = esperados[i] if esperados and i < len(esperados) else None
                tipos.append(self.inferir_expr(arg.valor, escopo, classe, funcao, esperado))
            return tipos

        def info(retorno: Tipo, builtin: str | None = None) -> Tipo:
            expr.info_chamada = InfoChamada(
                "builtin",
                nome,
                retorno=retorno,
                nome_builtin=builtin or nome,
            )
            return retorno

        if nome in {"println", "print"}:
            inferir_todos()
            return info(T_UNIT, "println" if nome == "println" else "print")
        if nome == "readLine":
            return info(T_STRING_NULL, "readLine")
        if nome == "readln":
            return info(T_STRING, "readln")
        if nome == "readInt":
            return info(T_INT, "readInt")
        if nome == "readLong":
            return info(T_LONG, "readLong")
        if nome == "readDouble":
            return info(T_DOUBLE, "readDouble")
        if nome == "thread":
            for arg in argumentos:
                if isinstance(arg.valor, Lambda):
                    self.inferir_expr(
                        arg.valor, escopo, classe, funcao,
                        tipo_funcao([], T_UNIT),
                    )
                else:
                    self.inferir_expr(arg.valor, escopo, classe, funcao)
            return info(Tipo("Thread"), "thread")
        if nome == "repeat":
            if argumentos:
                self.inferir_expr(argumentos[0].valor, escopo, classe, funcao, T_INT)
            if len(argumentos) > 1:
                self.inferir_expr(
                    argumentos[1].valor, escopo, classe, funcao,
                    tipo_funcao([T_INT], T_UNIT),
                )
            return info(T_UNIT, "repeatTop")

        esperado_elem = None
        if esperado is not None and (esperado.eh_lista or esperado.nome in {"Set", "MutableSet"} or esperado.eh_array):
            esperado_elem = esperado.elemento()
        if nome in {"listOf", "mutableListOf", "arrayListOf", "setOf", "mutableSetOf", "hashSetOf"}:
            tipos = inferir_todos()
            elemento = tipos_explicitos[0] if tipos_explicitos else (esperado_elem or T_ANY)
            if not tipos_explicitos and not tipos and esperado_elem is not None:
                elemento = esperado_elem
            elif not tipos_explicitos:
                for t in tipos:
                    elemento = tipo_comum(elemento, t) if elemento is not T_ANY else t
            if nome in {"listOf", "arrayListOf"}:
                retorno = tipo_lista(elemento)
            elif nome == "mutableListOf":
                retorno = tipo_lista(elemento, True)
            elif nome in {"setOf", "hashSetOf"}:
                retorno = Tipo("Set", (elemento,))
            else:
                retorno = Tipo("MutableSet", (elemento,))
            return info(retorno, nome)

        if nome in {"mapOf", "mutableMapOf", "linkedMapOf"}:
            tipos = inferir_todos()
            chave = tipos_explicitos[0] if len(tipos_explicitos) > 0 else (
                esperado.chave() if esperado is not None and esperado.eh_mapa else DESCONHECIDO
            )
            valor = tipos_explicitos[1] if len(tipos_explicitos) > 1 else (
                esperado.valor() if esperado is not None and esperado.eh_mapa else DESCONHECIDO
            )
            for t in tipos:
                if t.nome == "Pair" and len(t.args) == 2:
                    chave = tipo_comum(chave, t.args[0]) if not chave.eh_desconhecido else t.args[0]
                    valor = tipo_comum(valor, t.args[1]) if not valor.eh_desconhecido else t.args[1]
            retorno = tipo_mapa(chave, valor, nome != "mapOf")
            return info(retorno, nome)

        if nome == "arrayOf":
            tipos = inferir_todos()
            elemento = tipos_explicitos[0] if tipos_explicitos else (esperado_elem or T_ANY)
            if not tipos_explicitos:
                for t in tipos:
                    elemento = tipo_comum(elemento, t) if elemento is not T_ANY else t
            return info(tipo_array(elemento), "arrayOf")

        if nome in {"intArrayOf", "longArrayOf", "doubleArrayOf", "charArrayOf", "booleanArrayOf"}:
            inferir_todos()
            mapa = {
                "intArrayOf": "IntArray",
                "longArrayOf": "LongArray",
                "doubleArrayOf": "DoubleArray",
                "charArrayOf": "CharArray",
                "booleanArrayOf": "BooleanArray",
            }
            return info(Tipo(mapa[nome]), nome)

        if nome in {"emptyList", "emptySet", "emptyMap"}:
            if nome == "emptyList":
                elemento = tipos_explicitos[0] if tipos_explicitos else (esperado_elem or DESCONHECIDO)
                return info(tipo_lista(elemento), nome)
            if nome == "emptySet":
                elemento = tipos_explicitos[0] if tipos_explicitos else (esperado_elem or DESCONHECIDO)
                return info(Tipo("Set", (elemento,)), nome)
            chave = tipos_explicitos[0] if len(tipos_explicitos) > 0 else (
                esperado.chave() if esperado is not None and esperado.eh_mapa else DESCONHECIDO
            )
            valor = tipos_explicitos[1] if len(tipos_explicitos) > 1 else (
                esperado.valor() if esperado is not None and esperado.eh_mapa else DESCONHECIDO
            )
            return info(tipo_mapa(chave, valor), nome)

        if nome == "Regex":
            inferir_todos([T_STRING])
            return info(Tipo("Regex"), "Regex")

        if nome == "Pair":
            tipos = inferir_todos()
            a = tipos[0] if len(tipos) > 0 else DESCONHECIDO
            b = tipos[1] if len(tipos) > 1 else DESCONHECIDO
            return info(Tipo("Pair", (a, b)), "Pair")
        if nome == "Triple":
            tipos = inferir_todos()
            tipos += [DESCONHECIDO] * (3 - len(tipos))
            return info(Tipo("Triple", (tipos[0], tipos[1], tipos[2])), "Triple")

        if nome in {"require", "check"}:
            self.inferir_expr(argumentos[0].valor, escopo, classe, funcao, T_BOOLEAN) if argumentos else None
            inferir_todos()
            return info(T_UNIT, nome)
        if nome == "error":
            inferir_todos()
            return info(T_NOTHING, "error")
        if nome in {"maxOf", "minOf"}:
            tipos = inferir_todos()
            resultado = tipos[0] if tipos else DESCONHECIDO
            for t in tipos[1:]:
                resultado = tipo_comum(resultado, t)
            return info(resultado, nome)
        if nome == "abs":
            tipos = inferir_todos()
            return info(tipos[0] if tipos else DESCONHECIDO, nome)
        if nome in {"sqrt", "pow"}:
            inferir_todos()
            return info(T_DOUBLE, nome)

        if nome in {"String", "Int", "Long", "Double", "Float", "Boolean", "Char"}:
            inferir_todos()
            return info(PRIMITIVOS.get(nome, T_STRING), nome)

        inferir_todos()
        return info(DESCONHECIDO, nome)

    # --------------------------------------------------------------- membros
    def _inferir_acesso_membro(
        self,
        expr: AcessoMembro,
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
    ) -> Tipo:
        tipo_obj = self.inferir_expr(expr.objeto, escopo, classe, funcao)
        nome = expr.nome
        eh_seguro = expr.seguro

        if tipo_obj.nome == "ClasseRef":
            nome_classe = tipo_obj.classe or ""
            info_classe = self.info.classes.get(nome_classe)
            if info_classe is not None:
                if nome in info_classe.entradas_enum:
                    expr.info_membro = InfoMembro("enum", Tipo(info_classe.nome, classe=info_classe.nome))
                    return expr.info_membro.tipo
                for aninhada in self.info.classes.values():
                    if aninhada.nome == nome and aninhada.pai == nome_classe:
                        expr.info_membro = InfoMembro(
                            "classe", Tipo("ClasseRef", classe=nome)
                        )
                        return expr.info_membro.tipo
                prop = info_classe.buscar_propriedade(nome, self.info)
                if prop is not None:
                    tipo_prop = self._inferir_propriedade(prop, info_classe)
                    expr.info_membro = InfoMembro("propriedade", tipo_prop, propriedade=prop)
                    return tipo_prop
                metodos = info_classe.metodos.get(nome, [])
                if metodos:
                    metodo = metodos[0]
                    tipo = tipo_funcao(
                        [p.tipo for p in metodo.parametros], self._garantir_retorno(metodo)
                    )
                    expr.info_membro = InfoMembro("metodo", tipo, metodo=metodo)
                    return tipo
                if nome == "Companion":
                    expr.info_membro = InfoMembro("classe", Tipo("ClasseRef", classe=nome_classe))
                    return expr.info_membro.tipo
            # campos estáticos de classes Java
            estaticos = {
                ("Integer", "MAX_VALUE"): T_INT,
                ("Integer", "MIN_VALUE"): T_INT,
                ("Long", "MAX_VALUE"): T_LONG,
                ("Long", "MIN_VALUE"): T_LONG,
                ("Double", "NaN"): T_DOUBLE,
                ("Double", "POSITIVE_INFINITY"): T_DOUBLE,
                ("Math", "PI"): T_DOUBLE,
                ("Math", "E"): T_DOUBLE,
                ("System", "out"): T_ANY,
                ("System", "err"): T_ANY,
                ("Boolean", "TRUE"): T_BOOLEAN,
                ("Boolean", "FALSE"): T_BOOLEAN,
            }
            tipo = estaticos.get((nome_classe, nome), DESCONHECIDO)
            expr.info_membro = InfoMembro("estatica", tipo)
            return tipo

        if tipo_obj.eh_classe_usuario:
            info_classe = self.info.classes.get(tipo_obj.classe or "")
            if info_classe is not None:
                prop = info_classe.buscar_propriedade(nome, self.info)
                if prop is not None:
                    tipo_prop = self._inferir_propriedade(prop, info_classe)
                    tipo_prop = tipo_prop.com_anulavel(eh_seguro or tipo_prop.anulavel)
                    genero = "getter" if info_classe.eh_interface else "propriedade"
                    expr.info_membro = InfoMembro(genero, tipo_prop, propriedade=prop)
                    return tipo_prop
                if info_classe.eh_enum and nome in {"name", "ordinal"}:
                    tipo = T_STRING if nome == "name" else T_INT
                    expr.info_membro = InfoMembro("enum_prop", tipo)
                    return tipo
                if nome in {"message", "cause"} and self._eh_excecao(info_classe):
                    tipo = T_STRING_NULL if nome == "message" else T_ANY
                    expr.info_membro = InfoMembro("builtin", tipo, nome_builtin=nome)
                    return tipo
                metodos = info_classe.metodos.get(nome, [])
                if metodos:
                    metodo = metodos[0]
                    tipo = tipo_funcao(
                        [p.tipo for p in metodo.parametros], self._garantir_retorno(metodo)
                    )
                    expr.info_membro = InfoMembro("metodo", tipo, metodo=metodo)
                    return tipo

        if tipo_obj.eh_texto:
            if nome == "length":
                expr.info_membro = InfoMembro("builtin", T_INT, nome_builtin="length")
                return T_INT
            if nome == "indices":
                expr.info_membro = InfoMembro("builtin", tipo_range(T_INT), nome_builtin="indices")
                return expr.info_membro.tipo
            if nome == "lastIndex":
                expr.info_membro = InfoMembro("builtin", T_INT, nome_builtin="lastIndex")
                return T_INT

        if tipo_obj.eh_lista or tipo_obj.nome in {"Set", "MutableSet"} or tipo_obj.eh_array:
            if nome in {"size", "length"}:
                tipo = T_INT
                builtin = "size_array" if tipo_obj.eh_array else "size"
                expr.info_membro = InfoMembro("builtin", tipo, nome_builtin=builtin)
                return tipo
            if nome == "indices":
                expr.info_membro = InfoMembro("builtin", tipo_range(T_INT), nome_builtin="indices")
                return expr.info_membro.tipo
            if nome == "lastIndex":
                expr.info_membro = InfoMembro("builtin", T_INT, nome_builtin="lastIndex")
                return T_INT
            if nome == "first":
                expr.info_membro = InfoMembro("builtin", tipo_obj.elemento(), nome_builtin="first")
                return expr.info_membro.tipo
            if nome == "last":
                expr.info_membro = InfoMembro("builtin", tipo_obj.elemento(), nome_builtin="last")
                return expr.info_membro.tipo

        if tipo_obj.eh_mapa:
            if nome == "size":
                expr.info_membro = InfoMembro("builtin", T_INT, nome_builtin="size")
                return T_INT
            if nome == "keys":
                expr.info_membro = InfoMembro("builtin", Tipo("Set", (tipo_obj.chave(),)), nome_builtin="keys")
                return expr.info_membro.tipo
            if nome == "values":
                expr.info_membro = InfoMembro("builtin", Tipo("Collection", (tipo_obj.valor(),)), nome_builtin="values")
                return expr.info_membro.tipo
            if nome == "entries":
                expr.info_membro = InfoMembro(
                    "builtin", Tipo("Set", (Tipo("Entry", (tipo_obj.chave(), tipo_obj.valor())),)),
                    nome_builtin="entries",
                )
                return expr.info_membro.tipo

        if tipo_obj.nome == "Pair":
            if nome in {"first", "second"}:
                indice = 0 if nome == "first" else 1
                tipo = tipo_obj.args[indice] if len(tipo_obj.args) > indice else DESCONHECIDO
                expr.info_membro = InfoMembro("pair_prop", tipo, nome_builtin=nome)
                return tipo

        if tipo_obj.nome == "Triple":
            if nome in {"first", "second", "third"}:
                indice = {"first": 0, "second": 1, "third": 2}[nome]
                tipo = tipo_obj.args[indice] if len(tipo_obj.args) > indice else DESCONHECIDO
                expr.info_membro = InfoMembro("pair_prop", tipo, nome_builtin=nome)
                return tipo

        if tipo_obj.nome == "Indexed":
            if nome == "index":
                expr.info_membro = InfoMembro("builtin", T_INT, nome_builtin="indexed_index")
                return T_INT
            if nome == "value":
                tipo = tipo_obj.args[0] if tipo_obj.args else DESCONHECIDO
                expr.info_membro = InfoMembro("builtin", tipo, nome_builtin="indexed_value")
                return tipo

        if tipo_obj.nome == "ClassRef":
            if nome == "simpleName":
                expr.info_membro = InfoMembro("builtin", T_STRING, nome_builtin="simpleName")
                return T_STRING
            if nome == "name":
                expr.info_membro = InfoMembro("builtin", T_STRING, nome_builtin="className")
                return T_STRING

        if tipo_obj.nome == "Entry":
            if nome == "key":
                tipo = tipo_obj.args[0] if tipo_obj.args else DESCONHECIDO
                expr.info_membro = InfoMembro("entry_prop", tipo, nome_builtin="key")
                return tipo
            if nome == "value":
                tipo = tipo_obj.args[1] if len(tipo_obj.args) > 1 else DESCONHECIDO
                expr.info_membro = InfoMembro("entry_prop", tipo, nome_builtin="value")
                return tipo

        # fallback: propriedade presumida
        tipo = DESCONHECIDO
        if nome in {"size", "length"}:
            tipo = T_INT
        expr.info_membro = InfoMembro("desconhecida", tipo.com_anulavel(eh_seguro))
        return expr.info_membro.tipo

    # ------------------------------------------------------------- indexação
    def _inferir_indexacao(
        self,
        expr: Indexacao,
        escopo: Escopo,
        classe: InfoClasse | None,
        funcao: InfoFuncao | None,
    ) -> Tipo:
        tipo_obj = self.inferir_expr(expr.objeto, escopo, classe, funcao)
        tipo_indice = self.inferir_expr(expr.indice, escopo, classe, funcao)

        if tipo_obj.eh_mapa:
            expr.info_indexacao = InfoIndexacao("mapa", tipo_obj.valor())
            return tipo_obj.valor()

        if tipo_obj.eh_classe_usuario:
            info_classe = self.info.classes.get(tipo_obj.classe or "")
            if info_classe is not None:
                metodo = info_classe.buscar_metodo("get", 1, self.info)
                if metodo is not None:
                    retorno = self._garantir_retorno(metodo)
                    expr.info_indexacao = InfoIndexacao("usuario", retorno, metodo)
                    return retorno

        if tipo_obj.eh_array:
            expr.info_indexacao = InfoIndexacao("array", tipo_obj.elemento())
            return tipo_obj.elemento()
        if tipo_obj.eh_lista:
            expr.info_indexacao = InfoIndexacao("lista", tipo_obj.elemento())
            return tipo_obj.elemento()
        if tipo_obj.eh_texto:
            expr.info_indexacao = InfoIndexacao("texto", T_CHAR)
            return T_CHAR

        expr.info_indexacao = InfoIndexacao("desconhecida", DESCONHECIDO)
        return DESCONHECIDO
