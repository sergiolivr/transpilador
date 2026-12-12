# Transpilador Kotlin → Java

Projeto final da disciplina de Compiladores (3ª avaliação).

Transpilador que lê um programa em **Kotlin** (linguagem de origem) e gera um
programa equivalente em **Java** (linguagem de destino), com análise léxica,
análise sintática descendente recursiva, análise de tipos leve e geração de
código. O documento completo do trabalho — justificativa, tokens, gramática,
mapeamento semântico e limitações — está em **[DOCUMENTACAO.md](DOCUMENTACAO.md)**.

## Requisitos

- Python 3.10 ou superior (o transpilador usa apenas a biblioteca padrão).
- JDK 17 ou superior para compilar/executar o Java gerado.
  - Se o JDK não estiver no `PATH`, coloque um JDK portátil em `tools/jdk-*`
    ou defina `JAVA_HOME`. O projeto foi testado com o Temurin 21.

Não há dependências Python externas: não é preciso `pip install`.

## Como executar

Transpilar um arquivo:

```bash
python transpilar.py exemplos-origem/01_hello_world_paradigmas.kt
```

O Java gerado fica em `exemplos-java/01_hello_world_paradigmas/Programa.java`,
junto da biblioteca de apoio `Kt.java`.

Transpilar, compilar e executar:

```bash
python transpilar.py exemplos-origem/01_hello_world_paradigmas.kt --executar
```

Transpilar todos os exemplos de uma pasta:

```bash
python transpilar.py --lote exemplos-origem --saida exemplos-java
```

Inspecionar a análise léxica (tokens) ou a AST:

```bash
python transpilar.py exemplos-origem/03_estruturas_condicionais.kt --tokens
python transpilar.py exemplos-origem/03_estruturas_condicionais.kt --ast
```

Compilar o Java gerado manualmente (sem `--compilar`):

```bash
cd exemplos-java/01_hello_world_paradigmas
javac -encoding UTF-8 -d classes Programa.java Kt.java
java -cp classes Programa
```

No Windows também há atalhos:

```bat
transpilar.bat exemplos-origem\01_hello_world_paradigmas.kt --executar
testar.bat
```

## Testes

A suíte de ponta a ponta transpila, compila com `javac` e executa com `java`,
comparando a saída:

```bash
python testes/rodar_testes.py
```

Resultado atual: **17/17 testes passando**, incluindo os cinco casos próprios
(requisitos básicos, `when`/controle, classes/POO, coleções/lambdas e null
safety) e os exemplos 01–09 e 11–13 fornecidos pela disciplina.

Casos de teste ficam em `testes/casos/`:
`caso.kt`, `caso.entrada.txt` (opcional) e `caso.esperado.txt`.

## Estrutura do projeto

```text
.
├── transpilar.py                 # CLI (transpilar/compilar/executar)
├── transpilador/
│   ├── tokens.py                 # categorias, palavras reservadas e operadores
│   ├── lexer.py                  # análise léxica + strings com interpolação
│   ├── ast_no.py                 # nós da AST
│   ├── parser.py                 # análise sintática descendente recursiva
│   ├── tipos.py                  # modelo de tipos
│   ├── analisador_tipos.py       # símbolos, inferência e resolução
│   ├── gerador_java.py           # geração de código Java
│   └── runtime/Kt.java           # biblioteca de apoio do código gerado
├── testes/
│   ├── rodar_testes.py
│   └── casos/                    # entradas e saídas esperadas
├── exemplos-origem/              # programas Kotlin da 1ª unidade
├── exemplos-java/                # Java gerado para os exemplos suportados
├── docs/gramatica.ebnf           # gramática completa em EBNF
├── DOCUMENTACAO.md
└── README.md
```

## Funcionalidades suportadas

- `val`/`var` locais, de classe e de topo; `const val`; tipos explícitos e
  inferidos; `lateinit` (sem inicialização).
- Entrada/saída: `println`, `print`, `readLine`, `readln`, `readInt`,
  `readLong`, `readDouble`.
- Expressões aritméticas (`+ - * / %`), relacionais, lógicas (`&& || !`),
  incremento/decremento, Elvis (`?:`), chamada segura (`?.`), `!!`, `as`,
  `is`, `in`, intervalos (`..`, `..<`, `until`, `downTo`, `step`).
- Interpolação de strings (`$x`, `${expr}`) e strings cruas (`"""..."""`).
- `if/else` como comando e expressão; `when` com valores, faixas, tipo e sem
  sujeito; `while`, `do-while`, `for` em intervalos/coleções e desestruturação
  com `withIndex`; `break`/`continue` rotulados.
- Funções com parâmetros posicionais, nomeados, valores padrão, `vararg` e
  corpo em expressão; funções genéricas.
- Classes com construtor primário/secundário, herança, interfaces, `override`,
  `data class` (`toString`, `equals`, `hashCode`, `copy`, `componentN`),
  `enum class`, `object` e `companion object`.
- Coleções (`listOf`, `mutableListOf`, `setOf`, `mapOf`, arrays), lambdas,
  funções de alta ordem e as principais operações de `map`/`filter`/`fold`/
  `forEach`/`groupBy`/`associateBy`/`joinToString`.
- Sobrecarga de operadores (`plus`, `times`, `unaryMinus`, `compareTo`, `get`,
  `contains`), `try/catch/finally`, `.use`, exceções personalizadas e noções
  básicas de concorrência (`Thread`, `AtomicInteger`, `ReentrantLock`,
  `BlockingQueue`).

## Limitações conhecidas

Delegação de classes/propriedades (`by`), propriedades computadas por getter
personalizado, funções/propriedades de extensão, `infix fun` definidas pelo
usuário, corrotinas, anotações com efeito semântico, reflexão avançada e DSLs
com receptor não são geradas. Os exemplos `10_delegacao_e_generics.kt` e
`14_metaprogramacao_extensoes_dsl.kt` dependem desses recursos e não são
transpilados. A lista completa está em [DOCUMENTACAO.md](DOCUMENTACAO.md).

## Observação sobre os exemplos fornecidos

Três linhas dos arquivos `04_estruturas_repeticao_e_desvios.kt`,
`12_concorrencia_e_sincronizacao.kt` e `13_tratamento_eventos_e_reatividade.kt`
continham um artefato de geração (um `\n` literal fora da string, o que torna o
arquivo Kotlin inválido). Essas três linhas foram corrigidas para
`println("...\n")` para que os exemplos pudessem ser compilados e testados.

## Repositório

Link do repositório:
(`https://github.com/sergiolivr/transpilador`).
