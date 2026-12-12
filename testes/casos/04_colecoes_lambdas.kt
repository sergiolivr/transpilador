// Coleções e funções de alta ordem: filter, map, fold, groupBy,
// forEach, forEachIndexed e data class.

data class Produto(val nome: String, val preco: Double, val quantidade: Int)

fun main() {
    val produtos = listOf(
        Produto("caneta", 2.5, 10),
        Produto("caderno", 15.0, 3),
        Produto("borracha", 1.0, 0)
    )

    val disponiveis = produtos.filter { it.quantidade > 0 }
    println(disponiveis.map { it.nome })

    val totalEstoque = produtos.fold(0.0) { acc, p -> acc + p.preco * p.quantidade }
    println("Total: $totalEstoque")

    val porPrimeiraLetra = produtos.groupBy { it.nome.substring(0, 1) }
    println(porPrimeiraLetra.keys)

    produtos.forEach { p -> println("${p.nome}: ${p.preco}") }

    val indice = mutableListOf<String>()
    produtos.forEachIndexed { i, p -> indice.add("$i-${p.nome}") }
    println(indice)

    val maior = produtos.fold(produtos.first()) { a, b ->
        if (b.preco > a.preco) b else a
    }
    println(maior.nome)
}
