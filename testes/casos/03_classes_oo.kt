// Classes, interface, herança, data class, objeto, valores padrão e copy.

interface Forma {
    fun area(): Double
    fun nome(): String
}

open class Retangulo(val largura: Double, val altura: Double) : Forma {
    override fun area(): Double = largura * altura
    override fun nome(): String = "Retângulo"
}

class Quadrado(lado: Double) : Retangulo(lado, lado) {
    override fun nome(): String = "Quadrado"
}

data class Ponto(val x: Int, val y: Int)

class Contador(var valor: Int = 0) {
    fun incrementar(): Int {
        valor += 1
        return valor
    }

    override fun toString(): String = "Contador($valor)"
}

fun main() {
    val formas: List<Forma> = listOf(Retangulo(2.0, 3.0), Quadrado(4.0))
    for (forma in formas) {
        println("${forma.nome()}: ${forma.area()}")
    }

    val p = Ponto(1, 2)
    val q = p.copy(x = 5)
    println(p)
    println(q)
    println(p == Ponto(1, 2))

    val c = Contador()
    println(c.incrementar())
    println(c.incrementar())
    println(c)
}
