// Null safety: tipos anuláveis, chamada segura, Elvis e asserção !!.

fun tamanho(texto: String?): Int {
    return texto?.length ?: 0
}

fun main() {
    val a: String? = null
    val b: String? = "Kotlin"

    println(tamanho(a))
    println(tamanho(b))
    println(a?.uppercase() ?: "vazio")
    println(b!!.lowercase())

    val leitura = readLine()
    val valor = leitura?.toIntOrNull() ?: -1
    println(valor * 2)
}
