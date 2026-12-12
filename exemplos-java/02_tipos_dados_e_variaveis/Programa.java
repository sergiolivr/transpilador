import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

public class Programa {
    public static final String VERSAO_TRANSPILADOR = "1.0.0-rc2";
    public static long contadorGlobalDeTokens = 0L;
    public static void demonstrarNullSafety() {
        System.out.println("--- Demonstração de Null Safety (Segurança contra Nulos) ---");
        final String autorTranspilador = "Equipe Compiladores 2026.2";
        final String diretorioSaidaPersonalizado = ((String) null);
        final String flagOpcional = "O3_EXTREMO";
        System.out.println(("Autor: " + String.valueOf(autorTranspilador) + " (tamanho: " + String.valueOf(autorTranspilador.length()) + ")"));
        final Integer tamanhoDiretorio = (diretorioSaidaPersonalizado == null ? null : diretorioSaidaPersonalizado.length());
        System.out.println(("Tamanho do diretório opcional (safe call): " + String.valueOf(tamanhoDiretorio)));
        final String pastaDestinoFinal = (diretorioSaidaPersonalizado != null ? diretorioSaidaPersonalizado : "/var/build/transpiler_default");
        System.out.println(("Diretório de destino resolvido via Elvis: " + String.valueOf(pastaDestinoFinal)));
        if (!Kt.eq(flagOpcional, null)) {
            {
                System.out.println(("Flag configurada (smart cast): " + String.valueOf(Kt.lowercase(flagOpcional))));
            }
        }
        final String flagSegura = Kt.notNull(flagOpcional);
        System.out.println(("Flag confirmada como não-nula: " + String.valueOf(flagSegura) + "\n"));
    }

    public static void main() {
        System.out.println("==================================================");
        System.out.println("      TIPOS DE DADOS, VARIÁVEIS E NULL SAFETY     ");
        System.out.println("==================================================\n");
        final int inteiro32 = 42;
        final long inteiro64 = 9876543210L;
        final float pontoFlutuanteSimples = 3.14159f;
        final double pontoFlutuanteDuplo = 2.718281828459;
        final boolean booleano = true;
        final char caractere = 'K';
        final String texto = "Kotlin Compilador";
        System.out.println(">>> TIPOS PRIMITIVOS E BÁSICOS:");
        System.out.println(("  Int (32 bits):     " + String.valueOf(inteiro32)));
        System.out.println(("  Long (64 bits):    " + String.valueOf(inteiro64)));
        System.out.println(("  Float (32 bits):   " + String.valueOf(pontoFlutuanteSimples)));
        System.out.println(("  Double (64 bits):  " + String.valueOf(pontoFlutuanteDuplo)));
        System.out.println(("  Boolean:           " + String.valueOf(booleano)));
        System.out.println(("  Char:              '" + String.valueOf(caractere) + "'"));
        System.out.println(("  String:            \"" + String.valueOf(texto) + "\"\n"));
        System.out.println(">>> IMUTABILIDADE ('val') vs MUTABILIDADE ('var'):");
        final double taxaAmortizacao = 0.15;
        int contagemPassos = 10;
        System.out.println(("  Passos iniciais (var): " + String.valueOf(contagemPassos)));
        contagemPassos += 5;
        System.out.println(("  Passos após alteração (var): " + String.valueOf(contagemPassos) + "\n"));
        System.out.println(">>> ESCOPOS E TEMPO DE VIDA:");
        System.out.println(("  Versão Global (top-level): " + String.valueOf(VERSAO_TRANSPILADOR)));
        final ModuloCompilacao modulo = new ModuloCompilacao("Front-end Lexer");
        modulo.processar();
        System.out.println(("  Tokens globais acumulados: " + String.valueOf(contadorGlobalDeTokens) + "\n"));
        demonstrarNullSafety();
        System.out.println("==================================================");
        System.out.println("Conclusão: O sistema de tipos estático do Kotlin elimina");
        System.out.println("erros de ponteiro nulo (o 'erro de um bilhão de dólares').");
        System.out.println("==================================================");
    }

    public static final class ModuloCompilacao {
        public final String nomeModulo;
        public boolean otimizacoesAtivas;
        public final long tempoInicioMs;
        public ModuloCompilacao(String nomeModulo) {
            this.nomeModulo = nomeModulo;
            this.otimizacoesAtivas = true;
            this.tempoInicioMs = System.currentTimeMillis();
        }

        public void processar() {
            final int limiarOtimizacao = 100;
            int iteracoesLocais = 0;
            while ((iteracoesLocais < 3)) {
                {
                    iteracoesLocais++;
                    contadorGlobalDeTokens += 250;
                }
            }
            System.out.println(("  [Membro] Módulo '" + String.valueOf(nomeModulo) + "' processou " + String.valueOf(iteracoesLocais) + " blocos (limiar: " + String.valueOf(limiarOtimizacao) + ")."));
        }

    }


    public static void main(String[] args) {
        main();
    }
}
