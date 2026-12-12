// Requisitos básicos: variáveis, entrada/saída, aritmética, lógica,
// condicional, repetição e funções com parâmetros posicionais/nomeados.

fun saudacao(nome: String, pontuacao: Int = 1): String {
    var texto = "Olá, $nome"
    repeat(pontuacao) { texto += "!" }
    return texto
}

fun soma(a: Int, b: Int): Int = a + b

fun main() {
    val nome = readLine() ?: "Mundo"

    var contador = 0
    var total = 0
    while (contador < 3) {
        contador++
        total += contador * 2
    }

    println("Nome: $nome")
    println("Total: $total")
    println(saudacao(nome))
    println(saudacao(nome = "Kotlin", pontuacao = 3))
    println("Soma: ${soma(b = 7, a = 5)}")

    val media = if (total > 10 && total % 2 == 0) total / 3 else 0
    println("Média: $media")

    for (i in 1..3) {
        print("$i ")
    }
    println()
}
