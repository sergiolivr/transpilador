# Projeto Final do Transpilador — Kotlin → Java

**Disciplina:** Compiladores — 3ª avaliação
**Trabalho:** implementação de um transpilador
**Linguagem de origem:** Kotlin
**Linguagem de destino:** Java
**Implementação do transpilador:** Python 3.10+ (somente biblioteca padrão)
**Repositório:** preencher com a URL do GitHub/GitLab após o push
**Instruções de execução:** [README.md](README.md)

---

## 1. Linguagem de origem e linguagem de destino

- **Origem:** Kotlin, um subconjunto da linguagem com declarações de variáveis,
  funções, classes, interfaces, objetos, enums, data classes, expressões,
  condicionais, laços, exceções, coleções, lambdas e null safety.
- **Destino:** Java 17 (o código gerado usa `var`, lambdas, interfaces
  funcionais, `List`/`Set`/`Map`, `try/catch`, `Thread`, etc.).
- O transpilador gera um arquivo Java por arquivo Kotlin, com uma classe
  pública `Programa` que agrupa as funções/propriedades de topo e as classes
  Kotlin como classes estáticas aninhadas. Uma biblioteca de apoio `Kt.java`
  acompanha o código gerado e implementa operações sem equivalente Java direto.

## 2. Justificativa

Kotlin e Java rodam na JVM, mas têm modelos de escrita diferentes. Converter
Kotlin para Java é útil para:

- integrar código Kotlin a bases legadas ou ambientes que só aceitam Java;
- estudar, de forma prática, as fases clássicas de um compilador (léxica,
  sintática, semântica e geração de código);
- demonstrar o mapeamento de recursos modernos (null safety, data classes,
  lambdas, extensões da biblioteca padrão) para construções Java;
- permitir que programas Kotlin sejam analisados por ferramentas que só
  entendem Java, sem depender do compilador Kotlin.

O projeto também serve como exercício de **tradução dirigida pela sintaxe**:
cada construção da AST tem uma regra de geração correspondente em Java.

## 3. Visão geral da arquitetura

```text
código Kotlin
     │
     ▼
AnalisadorLexico (transpilador/lexer.py)  →  lista de Token
     │
     ▼
AnalisadorSintatico (transpilador/parser.py)  →  AST (ast_no.py)
     │
     ▼
AnalisadorTipos (transpilador/analisador_tipos.py)  →  AST anotada + tabela de símbolos
     │
     ▼
GeradorJava (transpilador/gerador_java.py)  →  Programa.java + Kt.java
     │
     ▼
javac / java (opcional, via CLI)
```

O transpilador é **descendente recursivo**: cada não-terminal da gramática tem
um método `_analisar_*` no parser. A análise léxica é manual. A análise de
tipos é deliberadamente leve: não tenta reproduzir toda a checagem de Kotlin,
mas obtém informação suficiente para gerar Java correto (tipos primitivos vs.
referências, membros de classes, lambdas, operadores, argumentos nomeados,
valores padrão e estreitamento de tipos em `when`/`if`).

## 4. Tokens suportados pela análise léxica

A análise léxica reconhece as seguintes categorias:

| Categoria | Descrição | Exemplos |
| :--- | :--- | :--- |
| `PALAVRA_CHAVE` | palavras-chave rígidas de Kotlin | `fun`, `val`, `var`, `if`, `when`, `for` |
| `IDENTIFICADOR` | nomes de variáveis, funções, classes e palavras contextuais | `contador`, `main`, `data`, `override` |
| `INTEIRO` | literal inteiro de 32 bits | `42`, `0xFF`, `0b1010`, `1_000` |
| `LONGO` | literal inteiro de 64 bits | `9876543210L`, `0xFFL` |
| `FLUTUANTE` | literal `Float` | `3.14f`, `1e3f` |
| `REAL` | literal `Double` | `2.718`, `1.0e-3` |
| `CARACTERE` | literal de caractere | `'a'`, `'\n'`, `'A'` |
| `TEXTO` | literal de string, com partes de interpolação | `"Olá"`, `"$nome"`, `"${x + 1}"` |
| `OPERADOR` | operadores, delimitadores e pontuação | `+`, `?:`, `->`, `..`, `{` |
| `FIM` | fim do arquivo | — |

### 4.1 Palavras-chave rígidas

São reservadas e não podem ser usadas como identificadores:

`as`, `break`, `class`, `continue`, `do`, `else`, `false`, `for`, `fun`,
`if`, `in`, `interface`, `is`, `null`, `object`, `package`, `return`,
`super`, `this`, `throw`, `true`, `try`, `typealias`, `typeof`, `val`,
`var`, `when`, `while`.

### 4.2 Palavras contextuais (soft keywords)

Não são reservadas em Kotlin; o analisador sintático as reconhece em posições
específicas (modificadores, declarações e acessores):

`abstract`, `annotation`, `by`, `catch`, `companion`, `const`, `constructor`,
`crossinline`, `data`, `delegate`, `dynamic`, `enum`, `expect`, `external`,
`field`, `file`, `final`, `finally`, `get`, `import`, `infix`, `init`,
`inline`, `inner`, `internal`, `lateinit`, `noinline`, `open`, `operator`,
`out`, `override`, `param`, `private`, `property`, `protected`, `public`,
`receiver`, `reified`, `sealed`, `set`, `setparam`, `suspend`, `tailrec`,
`vararg`, `where`.

### 4.3 Literais

| Tipo | Regra (aproximada) | Exemplos |
| :--- | :--- | :--- |
| Inteiro decimal | `[0-9][0-9_]*` | `0`, `42`, `1_000_000` |
| Inteiro hexadecimal | `0[xX][0-9a-fA-F_]+` | `0xFF`, `0x1F_2A` |
| Inteiro binário | `0[bB][01_]+` | `0b1010` |
| Longo | literal inteiro com sufixo `L`/`l`, ou valor fora da faixa de `Int` | `10L`, `9876543210` |
| Float | decimal com sufixo `f`/`F`, com ponto e/ou expoente | `3.14f`, `1e3f` |
| Double | decimal com ponto e/ou expoente, sem sufixo | `2.718`, `1.0e-3` |
| Caractere | `'` + caractere ou escape + `'` | `'K'`, `'\n'`, `'\\'`, `'é'` |
| Texto | `"..."` com escapes e interpolação, ou `"""..."""` cru | `"Olá"`, `"$nome"`, `"""linha1\nlinha2"""` |
| Booleano | `true` / `false` | `true` |
| Nulo | `null` | `null` |

Escapes reconhecidos em strings e caracteres: `\n`, `\r`, `\t`, `\b`, `\f`,
`\\`, `\"`, `\'`, `\$`, `\0`, `\uXXXX`.

Interpolação:

- `$identificador` insere o valor da variável;
- `${expressão}` analisa e transpila uma expressão completa;
- `\$` produz um cifrão literal;
- strings cruas (`"""..."""`) não processam escapes, mas processam `$`.

### 4.4 Operadores e símbolos

Agrupados por função (o lexer usa casamento maximal, do maior para o menor):

| Grupo | Símbolos |
| :--- | :--- |
| Aritméticos | `+`, `-`, `*`, `/`, `%` |
| Atribuição | `=`, `+=`, `-=`, `*=`, `/=`, `%=` |
| Incremento | `++`, `--` |
| Relacionais | `<`, `>`, `<=`, `>=`, `==`, `!=`, `===`, `!==` |
| Lógicos | `&&`, `||`, `!` |
| Null safety | `?`, `?.`, `?:`, `!!` |
| Intervalos | `..`, `..<` |
| Infixos da biblioteca | `until`, `downTo`, `step`, `to` (reconhecidos como identificadores) |
| Conversão/tipo | `as`, `is`, `!in`, `!is` |
| Delimitadores | `(`, `)`, `[`, `]`, `{`, `}` |
| Separação | `,`, `;`, `.`, `:`, `@` |
| Funções/lambdas | `->` |
| Referência de classe | `::` |
| Bit a bit (tolerados) | `&`, `\|`, `^`, `~` |

### 4.5 Comentários e espaços em branco

- `// comentário de linha` é ignorado até o fim da linha.
- `/* comentário de bloco */` é ignorado; comentários de bloco podem ser
  aninhados (`/* ... /* ... */ ... */`), como em Kotlin.
- Espaços, tabs e quebras de linha separam tokens. O parser não exige `;` ao
  final dos comandos (Kotlin usa inferência de fim de linha); `;` é aceito.

### 4.6 Erros léxicos

Todo erro carrega linha, coluna e o trecho da linha. Exemplos detectados:
string não encerrada, comentário de bloco não encerrado, escape Unicode
inválido, literal numérico malformado, caractere inesperado e interpolação
`${` não encerrada.

## 5. Gramática

A gramática completa em EBNF está em [`docs/gramatica.ebnf`](docs/gramatica.ebnf).
Resumo das produções principais:

```ebnf
programa        = [ "package" nome_qualificado ]
                  { "import" nome_qualificado [ "." "*" ] [ "as" IDENT ] }
                  { declaracao } EOF ;

declaracao      = { modificador } ( funcao | propriedade | classe | objeto | typealias ) ;

funcao          = "fun" [ genericos ] [ tipo "." ] IDENT
                  "(" [ parametros ] ")" [ ":" tipo ]
                  ( "=" expressao | bloco | ε ) ;

propriedade     = ( "val" | "var" ) IDENT [ ":" tipo ]
                  ( "=" expressao | "by" expressao | ε )
                  { acessor } ;

classe          = "class" IDENT [ genericos ] [ "(" parametros ")" ]
                  [ ":" supertipos ] [ "{" membros "}" ] ;
interface       = "interface" IDENT [ genericos ] [ ":" supertipos ] [ "{" membros "}" ] ;
objeto          = "object" IDENT [ ":" supertipos ] [ "{" membros "}" ] ;

parametro       = { modificador } IDENT ":" tipo [ "=" expressao ] ;

comando         = bloco | declaracao_local | atribuicao | expressao_comando
                | "if" "(" expressao ")" comando [ "else" comando ]
                | "when" [ "(" expressao ")" ] "{" entradas_when "}"
                | "while" "(" expressao ")" comando
                | "do" comando "while" "(" expressao ")"
                | "for" "(" padrao "in" expressao ")" comando
                | "return" [ expressao ] | "break" [ "@" IDENT ]
                | "continue" [ "@" IDENT ] | "throw" expressao
                | "try" bloco { "catch" "(" IDENT ":" tipo ")" bloco }
                  [ "finally" bloco ]
                | IDENT "@" comando ;

expressao       = disjuncao ;
disjuncao       = conjuncao { "||" conjuncao } ;
conjuncao       = igualdade { "&&" igualdade } ;
igualdade       = comparacao { ( "==" | "!=" | "===" | "!==" ) comparacao } ;
comparacao      = checagem_tipo { ( "<" | ">" | "<=" | ">=" ) checagem_tipo } ;
checagem_tipo   = elvis { ( "in" | "!in" | "is" | "!is" ) ( elvis | tipo ) } ;
elvis           = infixo [ "?:" elvis ] ;
infixo          = range { ( "until" | "downTo" | "step" | "to" ) range } ;
range           = aditivo { ( ".." | "..<" ) aditivo } ;
aditivo         = multiplicativo { ( "+" | "-" ) multiplicativo } ;
multiplicativo  = conversao { ( "*" | "/" | "%" ) conversao } ;
conversao       = prefixo { "as" [ "?" ] tipo } ;
prefixo         = ( "-" | "+" | "!" | "++" | "--" ) prefixo | posfixo ;
posfixo         = primario { chamada | "." IDENT | "?." IDENT | "[" expressao "]"
                           | "!!" | "++" | "--" | "::" "class" | lambda } ;
primario        = literal | IDENT | "this" | "super" | "(" expressao ")"
                | lambda | "if" ... | "when" ... | "try" ... ;
```

### 5.1 Precedência e associatividade

Da menor para a maior precedência:

| Nível | Operadores | Associatividade |
| :--- | :--- | :--- |
| 1 | `\|\|` | esquerda |
| 2 | `&&` | esquerda |
| 3 | `==`, `!=`, `===`, `!==` | esquerda |
| 4 | `<`, `>`, `<=`, `>=` | esquerda |
| 5 | `in`, `!in`, `is`, `!is` | esquerda |
| 6 | `?:` | direita |
| 7 | `to`, `until`, `downTo`, `step` | esquerda |
| 8 | `..`, `..<` | esquerda |
| 9 | `+`, `-` | esquerda |
| 10 | `*`, `/`, `%` | esquerda |
| 11 | `as`, `as?` | esquerda |
| 12 | `-`, `+`, `!`, `++`, `--` (prefixo) | direita |
| 13 | chamada, `.`, `?.`, `[]`, `!!`, `++`/`--` (pós-fixo) | esquerda |

Essa ordem reproduz a precedência de Kotlin usada nos exemplos: `a + b * c`
é `a + (b * c)`, `a > b && b > c` é `(a > b) && (b > c)` e
`1..5 step 2` é `(1..5) step 2`.

## 6. Análise sintática

O parser é um **analisador descendente recursivo** com um token de lookahead.
Cada produção tem um método:

- `_analisar_declaracao`, `_analisar_funcao`, `_analisar_propriedade`,
  `_analisar_classe`, `_analisar_objeto`, `_analisar_alias`;
- `_analisar_comando`, `_analisar_se`, `_analisar_quando`, `_analisar_para`,
  `_analisar_enquanto`, `_analisar_faca_enquanto`, `_analisar_tente`;
- níveis de expressão (`_analisar_disjuncao`, `_analisar_conjuncao`,
  `_analisar_igualdade`, `_analisar_comparacao`, `_analisar_checagem_tipo`,
  `_analisar_elvis`, `_analisar_infixo`, `_analisar_range`,
  `_analisar_aditivo`, `_analisar_multiplicativo`, `_analisar_conversao`,
  `_analisar_prefixo`, `_analisar_posfixo`, `_analisar_primario`).

A AST (`transpilador/ast_no.py`) tem nós para declarações, comandos,
expressões e tipos. Cada nó guarda linha e coluna; o analisador de tipos
acrescenta atributos como `tipo`, `info_chamada`, `info_membro`,
`info_indexacao`, `info_laco` e `info_binario`, consumidos pelo gerador.

Erros sintáticos informam linha, coluna, token encontrado e o que era
esperado:

```text
[análise sintática] linha 61, coluna 21: esperado '->' na entrada do 'when'
  in 200..299 -> "AVISO..."
              ^
```

Casos especiais tratados:

- **fim de comando por nova linha**: em corpos de `when` sem chaves, um
  `in`/`is` no início de uma nova linha é interpretado como a próxima
  condição, não como operador da expressão anterior;
- **argumentos de tipo explícitos** (`mutableListOf<Thread>()`): o parser tenta
  interpretar `<...>` como argumentos de tipo e desfaz a tentativa quando não
  é seguido de chamada;
- **receptor de extensão** (`fun String.foo()`): reconhecido por lookahead com
  retrocesso;
- **lambda final/trailing lambda**: `lista.map { ... }` é tratado como chamada
  com a lambda como último argumento;
- **rótulos**: `rotulo@ for`, `break@rotulo`, `continue@rotulo`.

## 7. Análise semântica e de tipos

O analisador de tipos faz uma passagem de coleta e outra de inferência:

1. **Coleta**: registra classes (com pai, membros, construtor, interface,
   data/enum/object/companion), funções (parâmetros, retorno, genéricos,
   estático), propriedades, aliases e nomes genéricos.
2. **Inferência**: percorre corpos de funções, propriedades, construtores e
   blocos `init`, mantendo escopos léxicos.

O modelo de tipos (`tipos.py`) distingue:

- primitivos `Int`, `Long`, `Float`, `Double`, `Boolean`, `Char`;
- `String`, `Unit`, `Any`, `Nothing`, `Null`;
- coleções `List`, `MutableList`, `Set`, `MutableSet`, `Map`, `MutableMap`,
  `Array`, `IntArray`, `CharArray`, etc.;
- `Pair`, `Triple`, `Indexed`, `Range`, tipos de função e classes do usuário;
- anulabilidade (`T?`) e parâmetros genéricos.

Recursos da inferência:

- tipo de literais, variáveis, chamadas, membros, indexação e operadores;
- resolução de funções/métodos/construtores por nome e aridade, com valores
  padrão e argumentos nomeados;
- funções de alta ordem: a lambda recebe o tipo esperado do parâmetro
  (`F1`, `Act1`, `Pred1`, etc.), permitindo que `it` seja tipado;
- **estreitamento** (*smart cast*) em `if`/`when` com `is` e comparações com
  `null`; a AST registra o tipo estreitado e o gerador insere o cast Java;
- sobrecarga de operadores: se a classe do operando define `plus`, `times`,
  `minus`, `unaryMinus`, `compareTo`, `get` ou `contains`, a operação é
  traduzida para a chamada do método correspondente;
- preenchimento de argumentos padrão no ponto de chamada;
- reordenação de argumentos nomeados para a ordem posicional de Java;
- variáveis locais capturadas e mutadas dentro de lambdas são promovidas a
  arrays de um elemento, porque Java exige variáveis efetivamente finais em
  lambdas.

## 8. Geração de código Java

O gerador (`gerador_java.py`) percorre a AST anotada e emite:

```java
import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

public class Programa {
    // propriedades de topo → campos static
    // funções de topo → métodos static
    // classes Kotlin → classes static aninhadas
    // wrapper public static void main(String[] args)
}
```

### 8.1 Mapeamento de tipos

| Kotlin | Java |
| :--- | :--- |
| `Int`, `Long`, `Float`, `Double`, `Boolean`, `Char` | `int`, `long`, `float`, `double`, `boolean`, `char` |
| `Int?`, `Long?`, ... | `Integer`, `Long`, `Float`, `Double`, `Boolean`, `Character` |
| `String` | `String` |
| `Unit` | `void` |
| `Any` | `Object` |
| `List<T>` / `MutableList<T>` | `List<T>` |
| `Set<T>` / `MutableSet<T>` | `Set<T>` |
| `Map<K,V>` / `MutableMap<K,V>` | `Map<K,V>` |
| `Array<T>` | `T[]` (elementos boxed) |
| `IntArray`, `CharArray`, ... | `int[]`, `char[]`, ... |
| `Pair<A,B>` / `Triple<A,B,C>` | `Kt.Pair<A,B>` / `Kt.Triple<A,B,C>` |
| `(A,B) -> R` | `Kt.F2<A,B,R>` |
| `(A) -> Unit` | `Kt.Act1<A>` |
| `(A) -> Boolean` | `Kt.Pred1<A>` |
| `() -> Unit` | `Runnable` |
| `Regex` | `java.util.regex.Pattern` |

### 8.2 Classes, data classes, enums e objetos

- Construtor primário vira construtor Java; propriedades `val`/`var` do
  construtor viram campos e são atribuídas no construtor.
- Construtores secundários delegam com `this(...)`/`super(...)`.
- `data class` gera `toString`, `equals`, `hashCode`, `copy` e `componentN`
  (se o usuário não os tiver definido).
- `enum class` vira `enum` Java.
- `object` vira classe aninhada com membros estáticos.
- `companion object` tem seus membros promovidos a membros estáticos da
  classe externa, permitindo `Classe.metodo()`.
- Interfaces geram métodos abstratos ou `default`; propriedades de interface
  viram getters abstratos, e classes que as sobrescrevem geram o getter.
- Herança e interfaces são mapeadas para `extends`/`implements`.
- Classes e membros `private`/`protected`/`public` preservam a visibilidade
  (com `internal` tratado como `public`).
- Classes aninhadas usam nomes qualificados (`Externa.Interna`).

### 8.3 Null safety

| Kotlin | Java gerado |
| :--- | :--- |
| `T?` | tipo referência (ou boxed) |
| `x?.m` | `(x == null ? null : x.m)` |
| `x ?: y` | ternário quando `x` é simples; `Kt.elvis(() -> x, () -> y)` quando há efeito colateral |
| `x!!` | `Kt.notNull(x)` |
| smart cast | cast explícito para o tipo estreitado (`((Integer) obj)`, `((String) obj)`) |

### 8.4 Operadores

- `+` com `String` vira concatenação Java; os demais operadores aritméticos
  usam os operadores nativos (com promoção numérica de Java).
- `==`/`!=` usam `Kt.eq` (baseado em `Objects.equals`) para referências e
  `==` nativo para primitivos.
- `<`, `>`, `<=`, `>=` usam operador nativo para primitivos e
  `Kt.compare(a,b)` para referências/`Comparable`.
- `in`/`!in` viram `Kt.contains(contêiner, item)` ou `contêiner.contains(item)`.
- `is`/`!is` viram `instanceof` com o tipo Java (boxed para primitivos).
- Operadores definidos pelo usuário viram chamadas `plus`, `times`,
  `unaryMinus`, `compareTo`, `get`, `contains`.
- `..`/`..<`, `until`, `downTo`, `step` alimentam o `for` C-style; fora de
  laços viram `Kt.range`.

### 8.5 Coleções, lambdas e biblioteca de apoio

O runtime `Kt.java` implementa:

- entrada/saída (`readLine`, `readln`, `readInt`, ...);
- construtores de coleções (`listOf`, `mutableListOf`, `setOf`, `mapOf`,
  `arrayOf`, `charArrayOf`, ...);
- operações funcionais (`map`, `filter`, `forEach`, `fold`, `any`, `all`,
  `count`, `groupBy`, `associateBy`, `sortedBy`, `withIndex`, ...), com
  sobrecargas para `Iterable` e arrays;
- utilitários de string (`uppercase`, `lowercase`, `trim`, `repeat`,
  `padStart`, `padEnd`, `split`, `matches`, `toIntOrNull`, ...);
- `Pair`, `Triple`, `Indexed`, `Range`, `withLock`, `use`, `thread`, `join`,
  `sleep` e wrappers para exceções checadas de concorrência/IO;
- interfaces funcionais `F0`–`F3`, `Act1`–`Act3` e `Pred1`.

### 8.6 Exceções, `.use` e concorrência

- `try/catch/finally` vira o equivalente Java. Exceções Kotlin são unchecked;
  quando o código gerado chama APIs Java que lançam exceções checadas
  (`Thread.join`, `BlockingQueue.put`, `BufferedReader.readLine`, etc.), o
  runtime as converte em `RuntimeException`.
- `.use { recurso -> ... }` vira `Kt.use`/`Kt.useValue`, que fecha o recurso
  em `finally`.
- `Thread`, `AtomicInteger`, `ReentrantLock.withLock`, `LinkedBlockingQueue`
  e `CountDownLatch` são mapeados para o runtime ou para chamadas Java diretas.

## 9. Decisões de projeto e sugestão do professor

A sugestão anotada foi começar pelos tokens/palavras reservadas, considerar
uma biblioteca que gera a sintaxe e então fazer a conversão para Java.

O projeto aplica a primeira e a terceira partes: a implementação começa no
lexer (tokens e palavras reservadas), passa por uma AST e termina na conversão
para Java. Quanto à biblioteca geradora de analisadores (por exemplo, ANTLR,
Flex/Bison ou Lark), ela foi **avaliada e deliberadamente não usada** porque:

- o enunciado    permite explicitamente a abordagem descendente com analisador
  recursivo;
- o lexer e  o  parser manuais deixam visíveis as etapas cobradas na avaliação
- evitam dependência externa e problemas de build/ambiente na entrega;
- permitem tratar detalhes específicos de Kotlin usados nos exemplos
  (interpolação com `${...}`, trailing lambda, argumentos nomeados, `when`
  sem sujeito, `in`/`is` em `when`, tipos de função com receptor).

## 10. Testes

### 10.1 Como executar

```bash
python testes/rodar_testes.py
```

A suíte transpila, compila com `javac` e executa com `java`, comparando a saída
com o esperado. O JDK é procurado no `PATH`, em `JAVA_HOME` e em `tools/jdk-*`.

### 10.2 Casos próprios

| Caso | Cobre |
| :--- | :--- |
| `01_requisitos_basicos` | `val`/`var`, entrada/saída, aritmética, lógica, `if`, `while`, `for`, funções com parâmetros padrão e nomeados, interpolação |
| `02_when_e_controle` | `when` com faixas e enum, `do-while`, `continue`, `withIndex`, `when` sem sujeito |
| `03_classes_oo` | interface, herança, `override`, `data class`, `copy`, `object`, valores padrão, igualdade |
| `04_colecoes_lambdas` | `filter`, `map`, `fold`, `groupBy`, `forEach`, `forEachIndexed`, `data class` |
| `05_null_safety` | `String?`, `?.`, `?:`, `!!`, `toIntOrNull`, leitura de entrada |

### 10.3 Exemplos

Os exemplos 01–09 e 11–13 de `exemplos-origem/` são transpilados, compilados e
executados pela suíte. Resultado atual: **17/17 testes passando**.

| Exemplo | Situação |
| :--- | :--- |
| 01–09 | transpila, compila e executa |
| 10 (delegação/generics) | não suportado (delegação e getter personalizado) |
| 11–13 | transpila, compila e executa |
| 14 (extensões/DSL) | não suportado (extensões e DSL com receptor) |

O Java gerado para os exemplos suportados está em `exemplos-java/`.

## 11. Limitações e trabalhos futuros

- **Delegação de classes/propriedades** (`class X : Y by obj`, `val x by lazy`,
  `Delegates.observable`): reconhecida na sintaxe, não gerada.
- **Propriedades computadas** com getter/setter personalizado em classes e
  **propriedades/funções de extensão**: não geradas (os exemplos 10 e 14
  dependem disso).
- **`infix fun` definidas pelo usuário**: o parser reconhece apenas os infixos
  da biblioteca (`to`, `until`, `downTo`, `step`).
- **Corrotinas, `suspend`, flows, canais Kotlin**: não suportados.
- **Reflexão avançada**, `::nome` (referência a função/propriedade),
  `object` como expressão, `sealed interface` com hierarquias complexas e
  DSLs com lambda de receptor: não suportados.
- **Genéricos de classes do usuário**: tipos genéricos são emitidos, mas
  classes genéricas do usuário podem ser geradas como tipos crus em alguns
  contextos.
- **Argumentos nomeados de funções da biblioteca**: são aceitos, mas
  reordenados apenas quando há uma assinatura de usuário conhecida; para
  builtins, a ordem de escrita é preservada.
- **Valores padrão que referenciam outros parâmetros**: o valor é emitido no
  ponto de chamada; referências a parâmetros anteriores não são substituídas.
- **Chamada segura em receptores complexos** (`foo()?.bar`): o receptor pode
  ser avaliado mais de uma vez; para variáveis simples o comportamento é
  correto.
- **`catch` de exceções checadas** que o corpo Java não lança pode ser
  rejeitado pelo `javac` (Kotlin não tem exceções checadas).
- **Literais unsigned**, `Char + Int` (Kotlin retorna `Char`, Java retorna
  `int`), igualdade de `Float.NaN` e outros detalhes numéricos de borda.
- **Pacotes e imports**: `package` é ignorado (o código vai para o pacote
  padrão); imports são usados apenas para reconhecer nomes conhecidos.

## 12. Repositório e instruções de execução

- **Repositório:** [github](https://github.com/sergiolivr/transpilador)
- **Requisitos:** Python 3.10+; JDK 17+ para compilar/executar o Java gerado.
- **Comando principal:**

  ```bash
  python transpilar.py <arquivo.kt> [--compilar] [--executar] [--tokens] [--ast]
  ```

- **Lote:**

  ```bash
  python transpilar.py --lote exemplos-origem --saida exemplos-java
  ```

- **Testes:**

  ```bash
  python testes/rodar_testes.py
  ```

- **Saída:** `exemplos-java/<nome-do-arquivo>/Programa.java` e `Kt.java`;
  com `--compilar`, os `.class` ficam em `classes/`.

## 13. Conclusão

O trabalho implementa as fases de análise léxica, análise sintática e geração
de código de um transpilador Kotlin → Java, com uma camada de análise de tipos
que viabiliza decisões de tradução (tipos, membros, lambdas, operadores,
argumentos nomeados e null safety). A suíte de testes valida a corretude de
ponta a ponta: o Java gerado é compilado e executado, e a saída é comparada
com a esperada. Os exemplos 01–09 e 11–13 são suportados; os
exemplos 10 e 14 usam recursos avançados (delegação, extensões e DSLs) que
ficam como trabalhos futuros.
