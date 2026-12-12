// when com valores, faixas e enum; do-while; desestruturação com withIndex.

enum class Nivel {
    BAIXO,
    MEDIO,
    ALTO
}

fun classificar(valor: Int): String {
    return when (valor) {
        in 0..10 -> "baixo"
        in 11..20 -> "médio"
        else -> "alto"
    }
}

fun descrever(nivel: Nivel): String = when (nivel) {
    Nivel.BAIXO -> "B"
    Nivel.MEDIO -> "M"
    Nivel.ALTO -> "A"
}

fun main() {
    println(classificar(5))
    println(classificar(15))
    println(classificar(99))
    println(descrever(Nivel.MEDIO))

    var i = 0
    do {
        i++
    } while (i < 3)
    println("i=$i")

    val itens = listOf("a", "b", "c")
    for ((indice, item) in itens.withIndex()) {
        if (indice == 1) continue
        println("$indice:$item")
    }

    when {
        i == 3 && itens.size == 3 -> println("ok")
        else -> println("falhou")
    }
}
