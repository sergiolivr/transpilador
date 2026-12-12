import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

public class Programa {
    public static List<String> formatarRelatorio(List<EtapaCompilacao> etapas, Kt.F1<EtapaCompilacao, String> transformador) {
        return Kt.map(etapas, transformador);
    }

    public static void main() {
        System.out.println("==================================================");
        System.out.println("         HELLO WORLD - KOTLIN MULTIPARADIGMA      ");
        System.out.println("         Transpilador Kotlin -> C (Compiladores)  ");
        System.out.println("==================================================\n");
        System.out.println("Olá, Mundo! Inicializando o transpilador Kotlin 2026.2...\n");
        System.out.println(">>> 1. ESTILO IMPERATIVO (Controle de fluxo explícito e mutabilidade):");
        int contadorEtapas = 0;
        final int totalEsperado = 3;
        while ((contadorEtapas < totalEsperado)) {
            {
                contadorEtapas++;
                System.out.println(("  [Imperativo] Preparando subsistema " + String.valueOf(contadorEtapas) + " de " + String.valueOf(totalEsperado) + "..."));
            }
        }
        System.out.println("  [Imperativo] Todos os subsistemas imperativos foram configurados.\n");
        System.out.println(">>> 2. ESTILO ORIENTADO A OBJETOS (Objetos com estado e comportamento):");
        final EtapaCompilacao etapaLexica = new EtapaCompilacao("Análise Léxica", "Conversão de caracteres em tokens");
        final EtapaCompilacao etapaSintatica = new EtapaCompilacao("Análise Sintática", "Construção da Árvore Sintática Abstrata (AST)");
        final EtapaCompilacao etapaGeracao = new EtapaCompilacao("Geração de Código", "Emissão do código C equivalente");
        final List<EtapaCompilacao> listaEtapas = Kt.<EtapaCompilacao>listOf(etapaLexica, etapaSintatica, etapaGeracao);
        etapaLexica.executar();
        etapaSintatica.executar();
        etapaGeracao.executar();
        System.out.println();
        System.out.println(">>> 3. ESTILO FUNCIONAL (Imutabilidade, Lambdas e Alta Ordem):");
        final List<EtapaCompilacao> etapasFinalizadas = Kt.filter(listaEtapas, (it) -> it.concluida);
        final List<String> relatorioFormatado = formatarRelatorio(etapasFinalizadas, (EtapaCompilacao etapa) -> ("  [Funcional] >> " + String.valueOf(Kt.uppercase(etapa.nome)) + " pronta para o pipeline"));
        Kt.forEach(relatorioFormatado, (String linha) -> System.out.println(linha));
        System.out.println("\n==================================================");
        System.out.println("Conclusão: Kotlin permite unir os paradigmas de forma natural e limpa.");
        System.out.println("==================================================");
    }

    public static final class EtapaCompilacao {
        public final String nome;
        public final String descricao;
        public boolean concluida;
        public EtapaCompilacao(String nome, String descricao) {
            this.nome = nome;
            this.descricao = descricao;
            this.concluida = false;
        }

        public void executar() {
            System.out.println(("  [OOP] Executando etapa: " + String.valueOf(nome) + " -> " + String.valueOf(descricao)));
            concluida = true;
        }

        @Override
        public String toString() {
            final String status = (concluida ? "CONCLUÍDA" : "PENDENTE");
            return ("[" + String.valueOf(status) + "] " + String.valueOf(nome) + ": " + String.valueOf(descricao));
        }

    }


    public static void main(String[] args) {
        main();
    }
}
