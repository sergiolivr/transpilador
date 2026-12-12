import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

public class Programa {
    public static CategoriaToken classificarLexema(String lexema) {
        return ((Kt.eq(lexema, "fun")) || (Kt.eq(lexema, "val")) || (Kt.eq(lexema, "var")) || (Kt.eq(lexema, "class")) || (Kt.eq(lexema, "if")) || (Kt.eq(lexema, "else")) || (Kt.eq(lexema, "when")) || (Kt.eq(lexema, "for")) || (Kt.eq(lexema, "while")) || (Kt.eq(lexema, "return")) ? CategoriaToken.PALAVRA_CHAVE : ((Kt.eq(lexema, "+")) || (Kt.eq(lexema, "-")) || (Kt.eq(lexema, "*")) || (Kt.eq(lexema, "/")) || (Kt.eq(lexema, "%")) || (Kt.eq(lexema, "=")) || (Kt.eq(lexema, "==")) || (Kt.eq(lexema, "!=")) ? CategoriaToken.OPERADOR : ((Kt.eq(lexema, "(")) || (Kt.eq(lexema, ")")) || (Kt.eq(lexema, "{")) || (Kt.eq(lexema, "}")) || (Kt.eq(lexema, "[")) || (Kt.eq(lexema, "]")) || (Kt.eq(lexema, ";")) || (Kt.eq(lexema, ",")) || (Kt.eq(lexema, ".")) ? CategoriaToken.DELIMITADOR : (((lexema.startsWith("\"") && lexema.endsWith("\""))) ? CategoriaToken.LITERAL_TEXTO : (((!Kt.eq(Kt.toIntOrNull(lexema), null) || !Kt.eq(Kt.toDoubleOrNull(lexema), null))) ? CategoriaToken.LITERAL_NUMERICO : ((Kt.matches(lexema, Kt.regex("[a-zA-Z_][a-zA-Z0-9_]*"))) ? CategoriaToken.IDENTIFICADOR : CategoriaToken.DESCONHECIDO))))));
    }

    public static String avaliarSeveridadeDiagnostico(int codigoErro) {
        return ((Kt.inRange(codigoErro, 100, 199)) ? "INFO: Informação diagnóstica do compilador." : ((Kt.inRange(codigoErro, 200, 299)) ? "AVISO (Warning): Prática desencorajada, mas compilação prossegue." : ((Kt.inRange(codigoErro, 300, 499)) ? "ERRO SINTÁTICO: Falha na análise gramatical, abortando fase." : ((!(Kt.inRange(codigoErro, 100, 500))) ? "CÓDIGO INVÁLIDO: Falha crítica interna do transpilador." : "ERRO DESCONHECIDO."))));
    }

    public static String processarExpressaoGenerica(Object objeto) {
        return ((((objeto) instanceof Integer)) ? ("Inteiro com valor dobrado: " + String.valueOf((((Integer) objeto) * 2))) : ((((objeto) instanceof String)) ? ("String em maiúsculas (tamanho " + String.valueOf(((String) objeto).length()) + "): " + String.valueOf(Kt.uppercase(((String) objeto)))) : ((((objeto) instanceof Boolean)) ? (((Boolean) objeto) ? "Booleano VERDADEIRO" : "Booleano FALSO") : ((((objeto) instanceof List)) ? ("Lista com " + String.valueOf(((List<Object>) objeto).size()) + " elemento(s)") : ("Tipo não mapeado: " + String.valueOf(objeto.getClass().getSimpleName()))))));
    }

    public static void main() {
        System.out.println("==================================================");
        System.out.println("           ESTRUTURAS CONDICIONAIS: IF & WHEN     ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. IF / ELSE COMO EXPRESSÃO:");
        final int linhasCodigo = 1250;
        final int nivelOtimizacao = 2;
        final String statusCompilador = (((linhasCodigo > 1000) && (nivelOtimizacao >= 2)) ? "Compilação OTIMIZADA para projetos de grande porte" : "Compilação PADRÃO / Rápida");
        System.out.println(("  Resultado do if-expressão: " + String.valueOf(statusCompilador) + "\n"));
        System.out.println(">>> 2. ESTRUTURA 'WHEN' COM MULTIVALORES E CONDIÇÕES:");
        final List<String> amostrasLexicas = Kt.<String>listOf("val", "+", "contador", "42", "\"compiladores\"", "{", "@invalido");
        for (String lexema : amostrasLexicas) {
            {
                final CategoriaToken categoria = classificarLexema(lexema);
                System.out.println(String.format("  Lexema: %-16s -> Categoria: %s", ("'" + String.valueOf(lexema) + "'"), categoria));
            }
        }
        System.out.println();
        System.out.println(">>> 3. 'WHEN' COM CHECAGEM DE INTERVALOS (IN / !IN):");
        final List<Integer> codigosTeste = Kt.<Integer>listOf(105, 204, 301, 999);
        for (int cod : codigosTeste) {
            {
                System.out.println(("  Código " + String.valueOf(cod) + " -> " + String.valueOf(avaliarSeveridadeDiagnostico(cod))));
            }
        }
        System.out.println();
        System.out.println(">>> 4. 'WHEN' COM VERIFICAÇÃO DE TIPOS (SMART CAST):");
        final List<Object> objetosDiversos = Kt.<Object>listOf(50, "transpiler_c", false, Kt.<String>listOf("token1", "token2"), 3.14);
        for (Object item : objetosDiversos) {
            {
                System.out.println(("  Item: " + String.valueOf(item) + " -> " + String.valueOf(processarExpressaoGenerica(item))));
            }
        }
        System.out.println("\n==================================================");
        System.out.println("Conclusão: O comando 'when' de Kotlin substitui os antigos");
        System.out.println("'switch-case' com muito mais segurança, expressividade e poder.");
        System.out.println("==================================================");
    }

    public enum CategoriaToken {
        PALAVRA_CHAVE, IDENTIFICADOR, LITERAL_NUMERICO, LITERAL_TEXTO, OPERADOR, DELIMITADOR, DESCONHECIDO
    }


    public static void main(String[] args) {
        main();
    }
}
