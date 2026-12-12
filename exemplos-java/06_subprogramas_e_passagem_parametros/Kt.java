import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

/**
 * Biblioteca de apoio do código Java gerado pelo transpilador Kotlin -> Java.
 *
 * Ela concentra operações que não têm equivalente Java direto (ou cuja
 * semântica difere), como listOf, map/filter, interpolação de strings com
 * utilitários, acesso polimórfico a arrays/listas e operadores de intervalo.
 */
public final class Kt {

    private Kt() {
    }

    private static final Scanner SCANNER = new Scanner(System.in);

    // ------------------------------------------------------------- entrada
    public static String readLine() {
        return SCANNER.hasNextLine() ? SCANNER.nextLine() : null;
    }

    public static String readln() {
        String linha = readLine();
        if (linha == null) {
            throw new NoSuchElementException("entrada padrão encerrada");
        }
        return linha;
    }

    public static int readInt() {
        return Integer.parseInt(readln().trim());
    }

    public static long readLong() {
        return Long.parseLong(readln().trim());
    }

    public static double readDouble() {
        return Double.parseDouble(readln().trim());
    }

    // --------------------------------------------------------- utilitários
    public static <T> T notNull(T valor) {
        if (valor == null) {
            throw new NullPointerException("valor nulo acessado com !!");
        }
        return valor;
    }

    public static <T> T elvis(Supplier<T> esquerda, Supplier<T> direita) {
        T valor = esquerda.get();
        return valor != null ? valor : direita.get();
    }

    public static void repeatTimes(int vezes, Act1<Integer> acao) {
        for (int i = 0; i < vezes; i++) {
            acao.accept(i);
        }
    }

    public static boolean eq(Object a, Object b) {
        return Objects.equals(a, b);
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    public static int compare(Object a, Object b) {
        if (a == b) {
            return 0;
        }
        if (a == null) {
            return -1;
        }
        if (b == null) {
            return 1;
        }
        if (a instanceof Number && b instanceof Number) {
            if (a instanceof Double || a instanceof Float || b instanceof Double || b instanceof Float) {
                return Double.compare(((Number) a).doubleValue(), ((Number) b).doubleValue());
            }
            return Long.compare(((Number) a).longValue(), ((Number) b).longValue());
        }
        if (a instanceof Character && b instanceof Character) {
            return Character.compare((Character) a, (Character) b);
        }
        if (a instanceof Boolean && b instanceof Boolean) {
            return Boolean.compare((Boolean) a, (Boolean) b);
        }
        if (a instanceof Comparable) {
            try {
                return ((Comparable) a).compareTo(b);
            } catch (ClassCastException ignored) {
                // segue para comparação por texto
            }
        }
        return String.valueOf(a).compareTo(String.valueOf(b));
    }

    // ------------------------------------------------------------ intervalos
    public static final class Range {
        public final long inicio;
        public final long fim;
        public final long passo;
        public final boolean ascendente;
        public final boolean inclusivo;

        public Range(long inicio, long fim, long passo, boolean ascendente, boolean inclusivo) {
            this.inicio = inicio;
            this.fim = fim;
            this.passo = passo;
            this.ascendente = ascendente;
            this.inclusivo = inclusivo;
        }

        @Override
        public String toString() {
            return inicio + (inclusivo ? ".." : "..<") + fim;
        }
    }

    public static Range range(Object inicio, Object fim, boolean inclusivo) {
        return new Range(toLong(inicio), toLong(fim), 1, true, inclusivo);
    }

    public static Range rangeDown(Object inicio, Object fim) {
        return new Range(toLong(inicio), toLong(fim), 1, false, true);
    }

    public static Range rangeStep(Object intervalo, Object passo) {
        if (intervalo instanceof Range) {
            Range r = (Range) intervalo;
            return new Range(r.inicio, r.fim, toLong(passo), r.ascendente, r.inclusivo);
        }
        return new Range(0, 0, toLong(passo), true, true);
    }

    public static boolean inRange(Object valor, Object inicio, Object fim) {
        return compare(valor, inicio) >= 0 && compare(valor, fim) <= 0;
    }

    public static boolean inRangeExclusive(Object valor, Object inicio, Object fim) {
        return compare(valor, inicio) >= 0 && compare(valor, fim) < 0;
    }

    public static boolean inRangeDown(Object valor, Object inicio, Object fim) {
        return compare(valor, inicio) <= 0 && compare(valor, fim) >= 0;
    }

    public static Range indices(Object container) {
        return new Range(0, size(container) - 1, 1, true, true);
    }

    public static int lastIndex(Object container) {
        return size(container) - 1;
    }

    // --------------------------------------------------------- pares / tuplas
    public static final class Pair<A, B> {
        public final A first;
        public final B second;

        public Pair(A first, B second) {
            this.first = first;
            this.second = second;
        }

        @Override
        public String toString() {
            return "(" + first + ", " + second + ")";
        }

        @Override
        public boolean equals(Object o) {
            if (this == o) return true;
            if (!(o instanceof Pair)) return false;
            Pair<?, ?> p = (Pair<?, ?>) o;
            return Objects.equals(first, p.first) && Objects.equals(second, p.second);
        }

        @Override
        public int hashCode() {
            return Objects.hash(first, second);
        }
    }

    public static final class Triple<A, B, C> {
        public final A first;
        public final B second;
        public final C third;

        public Triple(A first, B second, C third) {
            this.first = first;
            this.second = second;
            this.third = third;
        }

        @Override
        public String toString() {
            return "(" + first + ", " + second + ", " + third + ")";
        }
    }

    public static final class Indexed<T> {
        public final int index;
        public final T value;

        public Indexed(int index, T value) {
            this.index = index;
            this.value = value;
        }

        @Override
        public String toString() {
            return "IndexedValue(index=" + index + ", value=" + value + ")";
        }
    }

    public static <A, B> Pair<A, B> to(A a, B b) {
        return new Pair<>(a, b);
    }

    public static <A, B, C> Triple<A, B, C> triple(A a, B b, C c) {
        return new Triple<>(a, b, c);
    }

    // ------------------------------------------------------------- coleções
    @SafeVarargs
    public static <T> List<T> listOf(T... itens) {
        return new ArrayList<>(Arrays.asList(itens));
    }

    @SafeVarargs
    public static <T> List<T> mutableListOf(T... itens) {
        return new ArrayList<>(Arrays.asList(itens));
    }

    @SafeVarargs
    public static <T> List<T> arrayListOf(T... itens) {
        return new ArrayList<>(Arrays.asList(itens));
    }

    @SafeVarargs
    public static <T> Set<T> setOf(T... itens) {
        return new LinkedHashSet<>(Arrays.asList(itens));
    }

    @SafeVarargs
    public static <T> Set<T> mutableSetOf(T... itens) {
        return new LinkedHashSet<>(Arrays.asList(itens));
    }

    @SafeVarargs
    public static <T> Set<T> hashSetOf(T... itens) {
        return new HashSet<>(Arrays.asList(itens));
    }

    @SuppressWarnings("unchecked")
    public static <K, V> Map<K, V> mapOf(Object... pares) {
        Map<K, V> mapa = new LinkedHashMap<>();
        for (Object par : pares) {
            Pair<K, V> p = (Pair<K, V>) par;
            mapa.put(p.first, p.second);
        }
        return mapa;
    }

    @SuppressWarnings("unchecked")
    public static <K, V> Map<K, V> mutableMapOf(Object... pares) {
        return mapOf(pares);
    }

    @SuppressWarnings("unchecked")
    public static <K, V> Map<K, V> linkedMapOf(Object... pares) {
        return mapOf(pares);
    }

    public static <T> List<T> emptyList() {
        return new ArrayList<>();
    }

    public static <T> Set<T> emptySet() {
        return new LinkedHashSet<>();
    }

    public static <K, V> Map<K, V> emptyMap() {
        return new LinkedHashMap<>();
    }

    @SafeVarargs
    public static <T> T[] arrayOf(T... itens) {
        return itens;
    }

    public static int[] intArrayOf(int... itens) {
        return itens;
    }

    public static long[] longArrayOf(long... itens) {
        return itens;
    }

    public static double[] doubleArrayOf(double... itens) {
        return itens;
    }

    public static char[] charArrayOf(char... itens) {
        return itens;
    }

    public static boolean[] booleanArrayOf(boolean... itens) {
        return itens;
    }

    // --------------------------------------------------------- tamanho/acesso
    public static int size(Object container) {
        if (container == null) {
            return 0;
        }
        if (container instanceof Collection) {
            return ((Collection<?>) container).size();
        }
        if (container instanceof Map) {
            return ((Map<?, ?>) container).size();
        }
        if (container instanceof CharSequence) {
            return ((CharSequence) container).length();
        }
        if (container.getClass().isArray()) {
            return java.lang.reflect.Array.getLength(container);
        }
        if (container instanceof Iterable) {
            int n = 0;
            for (Object ignored : (Iterable<?>) container) {
                n++;
            }
            return n;
        }
        return 0;
    }

    public static int length(Object container) {
        return size(container);
    }

    @SuppressWarnings("unchecked")
    public static <T> T get(Object container, int indice) {
        if (container == null) {
            throw new NullPointerException("acesso indexado em nulo");
        }
        if (container.getClass().isArray()) {
            return (T) java.lang.reflect.Array.get(container, indice);
        }
        if (container instanceof List) {
            return ((List<T>) container).get(indice);
        }
        if (container instanceof CharSequence) {
            return (T) Character.valueOf(((CharSequence) container).charAt(indice));
        }
        throw new IllegalArgumentException("objeto não indexável: " + container.getClass());
    }

    public static <T> T getOrNull(List<T> lista, int indice) {
        if (indice < 0 || indice >= lista.size()) {
            return null;
        }
        return lista.get(indice);
    }

    public static <V> V getOrNull(Map<?, V> mapa, Object chave) {
        return mapa.get(chave);
    }

    public static void set(Object container, int indice, Object valor) {
        if (container == null) {
            throw new NullPointerException("atribuição indexada em nulo");
        }
        if (container.getClass().isArray()) {
            java.lang.reflect.Array.set(container, indice, valor);
            return;
        }
        if (container instanceof List) {
            @SuppressWarnings("unchecked")
            List<Object> lista = (List<Object>) container;
            lista.set(indice, valor);
            return;
        }
        throw new IllegalArgumentException("objeto não indexável: " + container.getClass());
    }

    public static void set(Object container, Object chave, Object valor) {
        if (container instanceof Map) {
            @SuppressWarnings("unchecked")
            Map<Object, Object> mapa = (Map<Object, Object>) container;
            mapa.put(chave, valor);
            return;
        }
        throw new IllegalArgumentException("objeto não é mapa: " + container.getClass());
    }

    public static boolean contains(Object container, Object item) {
        if (container == null) {
            return false;
        }
        if (container instanceof Collection) {
            return ((Collection<?>) container).contains(item);
        }
        if (container instanceof Map) {
            return ((Map<?, ?>) container).containsKey(item);
        }
        if (container instanceof CharSequence) {
            return container.toString().contains(String.valueOf(item));
        }
        if (container.getClass().isArray()) {
            int n = java.lang.reflect.Array.getLength(container);
            for (int i = 0; i < n; i++) {
                if (Objects.equals(java.lang.reflect.Array.get(container, i), item)) {
                    return true;
                }
            }
            return false;
        }
        try {
            return (Boolean) container.getClass().getMethod("contains", Object.class).invoke(container, item);
        } catch (ReflectiveOperationException e) {
            return false;
        }
    }

    public static <T> boolean remove(List<T> lista, Object item) {
        return lista.remove(item);
    }

    public static <T> boolean remove(Set<T> conjunto, Object item) {
        return conjunto.remove(item);
    }

    public static <T> T removeAt(List<T> lista, int indice) {
        return lista.remove(indice);
    }

    public static <T> T first(Iterable<T> fonte) {
        Iterator<T> it = fonte.iterator();
        if (!it.hasNext()) {
            throw new NoSuchElementException("coleção vazia");
        }
        return it.next();
    }

    public static <T> T first(T[] fonte) {
        if (fonte.length == 0) {
            throw new NoSuchElementException("array vazio");
        }
        return fonte[0];
    }

    public static char first(char[] fonte) {
        if (fonte.length == 0) {
            throw new NoSuchElementException("array vazio");
        }
        return fonte[0];
    }

    public static int first(int[] fonte) {
        if (fonte.length == 0) {
            throw new NoSuchElementException("array vazio");
        }
        return fonte[0];
    }

    public static <T> T last(Iterable<T> fonte) {
        T ultimo = null;
        boolean achou = false;
        for (T item : fonte) {
            ultimo = item;
            achou = true;
        }
        if (!achou) {
            throw new NoSuchElementException("coleção vazia");
        }
        return ultimo;
    }

    public static <T> T last(T[] fonte) {
        if (fonte.length == 0) {
            throw new NoSuchElementException("array vazio");
        }
        return fonte[fonte.length - 1];
    }

    public static char last(char[] fonte) {
        if (fonte.length == 0) {
            throw new NoSuchElementException("array vazio");
        }
        return fonte[fonte.length - 1];
    }

    public static <T> T single(Iterable<T> fonte) {
        Iterator<T> it = fonte.iterator();
        if (!it.hasNext()) {
            throw new NoSuchElementException("coleção vazia");
        }
        T valor = it.next();
        if (it.hasNext()) {
            throw new IllegalArgumentException("coleção com mais de um elemento");
        }
        return valor;
    }

    public static <T> T random(Iterable<T> fonte) {
        List<T> lista = toList(fonte);
        if (lista.isEmpty()) {
            throw new NoSuchElementException("coleção vazia");
        }
        return lista.get(new Random().nextInt(lista.size()));
    }

    // ------------------------------------------------------------- índices
    public static <T> List<Indexed<T>> withIndex(Iterable<T> fonte) {
        List<Indexed<T>> resultado = new ArrayList<>();
        int i = 0;
        for (T item : fonte) {
            resultado.add(new Indexed<>(i++, item));
        }
        return resultado;
    }

    public static <T> List<Indexed<T>> withIndex(T[] fonte) {
        List<Indexed<T>> resultado = new ArrayList<>();
        for (int i = 0; i < fonte.length; i++) {
            resultado.add(new Indexed<>(i, fonte[i]));
        }
        return resultado;
    }

    public static List<Indexed<Character>> withIndex(char[] fonte) {
        List<Indexed<Character>> resultado = new ArrayList<>();
        for (int i = 0; i < fonte.length; i++) {
            resultado.add(new Indexed<>(i, fonte[i]));
        }
        return resultado;
    }

    public static List<Indexed<Integer>> withIndex(int[] fonte) {
        List<Indexed<Integer>> resultado = new ArrayList<>();
        for (int i = 0; i < fonte.length; i++) {
            resultado.add(new Indexed<>(i, fonte[i]));
        }
        return resultado;
    }

    public static List<Indexed<Long>> withIndex(long[] fonte) {
        List<Indexed<Long>> resultado = new ArrayList<>();
        for (int i = 0; i < fonte.length; i++) {
            resultado.add(new Indexed<>(i, fonte[i]));
        }
        return resultado;
    }

    public static List<Indexed<Double>> withIndex(double[] fonte) {
        List<Indexed<Double>> resultado = new ArrayList<>();
        for (int i = 0; i < fonte.length; i++) {
            resultado.add(new Indexed<>(i, fonte[i]));
        }
        return resultado;
    }

    // --------------------------------------------------------- programação funcional
    public static <T, R> List<R> map(Iterable<T> fonte, F1<T, R> funcao) {
        List<R> resultado = new ArrayList<>();
        for (T item : fonte) {
            resultado.add(funcao.apply(item));
        }
        return resultado;
    }

    public static <T, R> List<R> map(T[] fonte, F1<T, R> funcao) {
        List<R> resultado = new ArrayList<>();
        for (T item : fonte) {
            resultado.add(funcao.apply(item));
        }
        return resultado;
    }

    public static <T, R> List<R> mapNotNull(Iterable<T> fonte, F1<T, R> funcao) {
        List<R> resultado = new ArrayList<>();
        for (T item : fonte) {
            R valor = funcao.apply(item);
            if (valor != null) {
                resultado.add(valor);
            }
        }
        return resultado;
    }

    public static <T, R> List<R> mapIndexed(Iterable<T> fonte, F2<Integer, T, R> funcao) {
        List<R> resultado = new ArrayList<>();
        int i = 0;
        for (T item : fonte) {
            resultado.add(funcao.apply(i++, item));
        }
        return resultado;
    }

    public static <T> List<T> filter(Iterable<T> fonte, Pred1<T> predicado) {
        List<T> resultado = new ArrayList<>();
        for (T item : fonte) {
            if (predicado.test(item)) {
                resultado.add(item);
            }
        }
        return resultado;
    }

    public static <T> List<T> filter(T[] fonte, Pred1<T> predicado) {
        List<T> resultado = new ArrayList<>();
        for (T item : fonte) {
            if (predicado.test(item)) {
                resultado.add(item);
            }
        }
        return resultado;
    }

    public static <T> List<T> filterNot(Iterable<T> fonte, Pred1<T> predicado) {
        List<T> resultado = new ArrayList<>();
        for (T item : fonte) {
            if (!predicado.test(item)) {
                resultado.add(item);
            }
        }
        return resultado;
    }

    public static <T> List<T> filterNotNull(Iterable<T> fonte) {
        List<T> resultado = new ArrayList<>();
        for (T item : fonte) {
            if (item != null) {
                resultado.add(item);
            }
        }
        return resultado;
    }

    public static <T> void forEach(Iterable<T> fonte, Act1<T> acao) {
        for (T item : fonte) {
            acao.accept(item);
        }
    }

    public static <T> void forEach(T[] fonte, Act1<T> acao) {
        for (T item : fonte) {
            acao.accept(item);
        }
    }

    public static <T> void forEachIndexed(Iterable<T> fonte, Act2<Integer, T> acao) {
        int i = 0;
        for (T item : fonte) {
            acao.accept(i++, item);
        }
    }

    public static <K, V> void forEachMap(Map<K, V> mapa, Act2<K, V> acao) {
        for (Map.Entry<K, V> entrada : mapa.entrySet()) {
            acao.accept(entrada.getKey(), entrada.getValue());
        }
    }

    public static <T, R> R fold(Iterable<T> fonte, R inicial, F2<R, T, R> funcao) {
        R acumulador = inicial;
        for (T item : fonte) {
            acumulador = funcao.apply(acumulador, item);
        }
        return acumulador;
    }

    public static <T> T reduce(Iterable<T> fonte, F2<T, T, T> funcao) {
        Iterator<T> it = fonte.iterator();
        if (!it.hasNext()) {
            throw new NoSuchElementException("coleção vazia");
        }
        T acumulador = it.next();
        while (it.hasNext()) {
            acumulador = funcao.apply(acumulador, it.next());
        }
        return acumulador;
    }

    public static <T> boolean any(Iterable<T> fonte, Pred1<T> predicado) {
        for (T item : fonte) {
            if (predicado.test(item)) {
                return true;
            }
        }
        return false;
    }

    public static <T> boolean all(Iterable<T> fonte, Pred1<T> predicado) {
        for (T item : fonte) {
            if (!predicado.test(item)) {
                return false;
            }
        }
        return true;
    }

    public static <T> boolean none(Iterable<T> fonte, Pred1<T> predicado) {
        return !any(fonte, predicado);
    }

    public static <T> int count(Iterable<T> fonte, Pred1<T> predicado) {
        int n = 0;
        for (T item : fonte) {
            if (predicado.test(item)) {
                n++;
            }
        }
        return n;
    }

    public static <T> int count(Iterable<T> fonte) {
        return size(fonte);
    }

    public static <T> T firstOrNull(Iterable<T> fonte) {
        Iterator<T> it = fonte.iterator();
        return it.hasNext() ? it.next() : null;
    }

    public static <T> T firstOrNull(Iterable<T> fonte, Pred1<T> predicado) {
        for (T item : fonte) {
            if (predicado.test(item)) {
                return item;
            }
        }
        return null;
    }

    public static <T> T lastOrNull(Iterable<T> fonte) {
        T ultimo = null;
        for (T item : fonte) {
            ultimo = item;
        }
        return ultimo;
    }

    public static <T> T find(Iterable<T> fonte, Pred1<T> predicado) {
        return firstOrNull(fonte, predicado);
    }

    public static <T> T findLast(Iterable<T> fonte, Pred1<T> predicado) {
        T ultimo = null;
        for (T item : fonte) {
            if (predicado.test(item)) {
                ultimo = item;
            }
        }
        return ultimo;
    }

    public static <T> T singleOrNull(Iterable<T> fonte) {
        Iterator<T> it = fonte.iterator();
        if (!it.hasNext()) {
            return null;
        }
        T valor = it.next();
        return it.hasNext() ? null : valor;
    }

    public static <T, R> List<R> flatMap(Iterable<T> fonte, F1<T, ? extends Iterable<R>> funcao) {
        List<R> resultado = new ArrayList<>();
        for (T item : fonte) {
            for (R interno : funcao.apply(item)) {
                resultado.add(interno);
            }
        }
        return resultado;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static <T, K extends Comparable> List<T> sortedBy(Iterable<T> fonte, F1<T, K> seletor) {
        List<T> resultado = toMutableList(fonte);
        Comparator<T> comparador = (a, b) -> ((Comparable) seletor.apply(a)).compareTo(seletor.apply(b));
        resultado.sort(comparador);
        return resultado;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static <T, K extends Comparable> List<T> sortedByDescending(Iterable<T> fonte, F1<T, K> seletor) {
        List<T> resultado = toMutableList(fonte);
        Comparator<T> comparador = (a, b) -> ((Comparable) seletor.apply(a)).compareTo(seletor.apply(b));
        resultado.sort(comparador.reversed());
        return resultado;
    }

    public static <T, K> Map<K, List<T>> groupBy(Iterable<T> fonte, F1<T, K> seletor) {
        Map<K, List<T>> resultado = new LinkedHashMap<>();
        for (T item : fonte) {
            K chave = seletor.apply(item);
            resultado.computeIfAbsent(chave, k -> new ArrayList<>()).add(item);
        }
        return resultado;
    }

    public static <T, K> Map<K, T> associateBy(Iterable<T> fonte, F1<T, K> seletor) {
        Map<K, T> resultado = new LinkedHashMap<>();
        for (T item : fonte) {
            resultado.put(seletor.apply(item), item);
        }
        return resultado;
    }

    public static <T, V> Map<T, V> associateWith(Iterable<T> fonte, F1<T, V> seletor) {
        Map<T, V> resultado = new LinkedHashMap<>();
        for (T item : fonte) {
            resultado.put(item, seletor.apply(item));
        }
        return resultado;
    }

    public static <T, R> R sumOf(Iterable<T> fonte, F1<T, R> seletor) {
        R soma = null;
        for (T item : fonte) {
            R valor = seletor.apply(item);
            if (soma == null) {
                soma = valor;
            } else if (soma instanceof Integer) {
                soma = (R) Integer.valueOf(((Integer) soma) + ((Number) valor).intValue());
            } else if (soma instanceof Long) {
                soma = (R) Long.valueOf(((Long) soma) + ((Number) valor).longValue());
            } else if (soma instanceof Double) {
                soma = (R) Double.valueOf(((Double) soma) + ((Number) valor).doubleValue());
            }
        }
        return soma;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static <T> List<T> sorted(Iterable<T> fonte) {
        List<T> resultado = toMutableList(fonte);
        resultado.sort((a, b) -> ((Comparable) a).compareTo(b));
        return resultado;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static <T> List<T> sortedDescending(Iterable<T> fonte) {
        List<T> resultado = sorted(fonte);
        Collections.reverse(resultado);
        return resultado;
    }

    public static <T> List<T> reversed(Iterable<T> fonte) {
        List<T> resultado = toMutableList(fonte);
        Collections.reverse(resultado);
        return resultado;
    }

    public static <T> List<T> distinct(Iterable<T> fonte) {
        return new ArrayList<>(new LinkedHashSet<>(toList(fonte)));
    }

    public static <T> List<T> shuffled(Iterable<T> fonte) {
        List<T> resultado = toMutableList(fonte);
        Collections.shuffle(resultado);
        return resultado;
    }

    public static <T> List<T> take(Iterable<T> fonte, int n) {
        List<T> resultado = new ArrayList<>();
        int i = 0;
        for (T item : fonte) {
            if (i++ >= n) {
                break;
            }
            resultado.add(item);
        }
        return resultado;
    }

    public static <T> List<T> drop(Iterable<T> fonte, int n) {
        List<T> resultado = new ArrayList<>();
        int i = 0;
        for (T item : fonte) {
            if (i++ >= n) {
                resultado.add(item);
            }
        }
        return resultado;
    }

    public static String joinToString(Iterable<?> fonte, String separador) {
        StringBuilder sb = new StringBuilder();
        boolean primeiro = true;
        for (Object item : fonte) {
            if (!primeiro) {
                sb.append(separador);
            }
            sb.append(item);
            primeiro = false;
        }
        return sb.toString();
    }

    public static String joinToString(Iterable<?> fonte) {
        return joinToString(fonte, ", ");
    }

    public static List<Integer> toList(Range intervalo) {
        List<Integer> resultado = new ArrayList<>();
        if (intervalo.ascendente) {
            for (long i = intervalo.inicio;
                 intervalo.inclusivo ? i <= intervalo.fim : i < intervalo.fim;
                 i += intervalo.passo) {
                resultado.add((int) i);
            }
        } else {
            for (long i = intervalo.inicio;
                 intervalo.inclusivo ? i >= intervalo.fim : i > intervalo.fim;
                 i -= intervalo.passo) {
                resultado.add((int) i);
            }
        }
        return resultado;
    }

    public static <T> List<T> toList(Iterable<T> fonte) {
        List<T> resultado = new ArrayList<>();
        for (T item : fonte) {
            resultado.add(item);
        }
        return resultado;
    }

    public static <T> List<T> toMutableList(Iterable<T> fonte) {
        return toList(fonte);
    }

    public static <T> Set<T> toSet(Iterable<T> fonte) {
        return new LinkedHashSet<>(toList(fonte));
    }

    public static <K, V> Map<K, V> toMutableMap(Map<K, V> fonte) {
        return new LinkedHashMap<>(fonte);
    }

    public static int sum(Iterable<? extends Number> fonte) {
        int total = 0;
        for (Number n : fonte) {
            total += n.intValue();
        }
        return total;
    }

    public static double average(Iterable<? extends Number> fonte) {
        double total = 0;
        int n = 0;
        for (Number numero : fonte) {
            total += numero.doubleValue();
            n++;
        }
        return n == 0 ? Double.NaN : total / n;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static <T> T minOrNull(Iterable<T> fonte) {
        T menor = null;
        for (T item : fonte) {
            if (menor == null || ((Comparable) item).compareTo(menor) < 0) {
                menor = item;
            }
        }
        return menor;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static <T> T maxOrNull(Iterable<T> fonte) {
        T maior = null;
        for (T item : fonte) {
            if (maior == null || ((Comparable) item).compareTo(maior) > 0) {
                maior = item;
            }
        }
        return maior;
    }

    public static <K, V, R> Map<K, R> mapValues(Map<K, V> mapa, F2<K, V, R> funcao) {
        Map<K, R> resultado = new LinkedHashMap<>();
        for (Map.Entry<K, V> e : mapa.entrySet()) {
            resultado.put(e.getKey(), funcao.apply(e.getKey(), e.getValue()));
        }
        return resultado;
    }

    public static <K, V, R> Map<R, V> mapKeys(Map<K, V> mapa, F2<K, V, R> funcao) {
        Map<R, V> resultado = new LinkedHashMap<>();
        for (Map.Entry<K, V> e : mapa.entrySet()) {
            resultado.put(funcao.apply(e.getKey(), e.getValue()), e.getValue());
        }
        return resultado;
    }

    // ------------------------------------------- sobrecargas para arrays
    public static <T, R> List<R> mapIndexed(T[] fonte, F2<Integer, T, R> funcao) {
        List<R> resultado = new ArrayList<>();
        for (int i = 0; i < fonte.length; i++) {
            resultado.add(funcao.apply(i, fonte[i]));
        }
        return resultado;
    }

    public static <T> void forEachIndexed(T[] fonte, Act2<Integer, T> acao) {
        for (int i = 0; i < fonte.length; i++) {
            acao.accept(i, fonte[i]);
        }
    }

    public static <T, R> R fold(T[] fonte, R inicial, F2<R, T, R> funcao) {
        R acumulador = inicial;
        for (T item : fonte) {
            acumulador = funcao.apply(acumulador, item);
        }
        return acumulador;
    }

    public static <T> boolean any(T[] fonte, Pred1<T> predicado) {
        for (T item : fonte) {
            if (predicado.test(item)) return true;
        }
        return false;
    }

    public static <T> boolean all(T[] fonte, Pred1<T> predicado) {
        for (T item : fonte) {
            if (!predicado.test(item)) return false;
        }
        return true;
    }

    public static <T> boolean none(T[] fonte, Pred1<T> predicado) {
        return !any(fonte, predicado);
    }

    public static <T> int count(T[] fonte, Pred1<T> predicado) {
        int n = 0;
        for (T item : fonte) {
            if (predicado.test(item)) n++;
        }
        return n;
    }

    public static <T> T firstOrNull(T[] fonte) {
        return fonte.length == 0 ? null : fonte[0];
    }

    public static <T> List<T> filterNot(T[] fonte, Pred1<T> predicado) {
        List<T> resultado = new ArrayList<>();
        for (T item : fonte) {
            if (!predicado.test(item)) resultado.add(item);
        }
        return resultado;
    }

    public static <T, R> List<R> flatMap(T[] fonte, F1<T, ? extends Iterable<R>> funcao) {
        List<R> resultado = new ArrayList<>();
        for (T item : fonte) {
            for (R interno : funcao.apply(item)) {
                resultado.add(interno);
            }
        }
        return resultado;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static <T, K extends Comparable> List<T> sortedBy(T[] fonte, F1<T, K> seletor) {
        List<T> resultado = new ArrayList<>(Arrays.asList(fonte));
        Comparator<T> comparador = (a, b) -> ((Comparable) seletor.apply(a)).compareTo(seletor.apply(b));
        resultado.sort(comparador);
        return resultado;
    }

    public static <T, K> Map<K, List<T>> groupBy(T[] fonte, F1<T, K> seletor) {
        Map<K, List<T>> resultado = new LinkedHashMap<>();
        for (T item : fonte) {
            K chave = seletor.apply(item);
            resultado.computeIfAbsent(chave, k -> new ArrayList<>()).add(item);
        }
        return resultado;
    }

    public static <T, K> Map<K, T> associateBy(T[] fonte, F1<T, K> seletor) {
        Map<K, T> resultado = new LinkedHashMap<>();
        for (T item : fonte) {
            resultado.put(seletor.apply(item), item);
        }
        return resultado;
    }

    public static <T, R> R sumOf(T[] fonte, F1<T, R> seletor) {
        R soma = null;
        for (T item : fonte) {
            R valor = seletor.apply(item);
            if (soma == null) {
                soma = valor;
            } else if (soma instanceof Integer) {
                soma = (R) Integer.valueOf(((Integer) soma) + ((Number) valor).intValue());
            } else if (soma instanceof Long) {
                soma = (R) Long.valueOf(((Long) soma) + ((Number) valor).longValue());
            } else if (soma instanceof Double) {
                soma = (R) Double.valueOf(((Double) soma) + ((Number) valor).doubleValue());
            }
        }
        return soma;
    }

    // ---------------------------------------------------- recursos / threads
    public static void withLock(Lock trava, Runnable bloco) {
        trava.lock();
        try {
            bloco.run();
        } finally {
            trava.unlock();
        }
    }

    public static <T> T withLockValue(Lock trava, F0<T> bloco) {
        trava.lock();
        try {
            return bloco.apply();
        } finally {
            trava.unlock();
        }
    }

    public static <T extends AutoCloseable> void use(T recurso, Act1<T> bloco) {
        try {
            bloco.accept(recurso);
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException(e);
        } finally {
            try {
                recurso.close();
            } catch (Exception e) {
                throw new RuntimeException(e);
            }
        }
    }

    public static <T extends AutoCloseable, R> R useValue(T recurso, F1<T, R> bloco) {
        try {
            return bloco.apply(recurso);
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new RuntimeException(e);
        } finally {
            try {
                recurso.close();
            } catch (Exception e) {
                throw new RuntimeException(e);
            }
        }
    }

    public static void join(Thread thread) {
        try {
            thread.join();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException(e);
        }
    }

    public static void sleep(long millis) {
        try {
            Thread.sleep(millis);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException(e);
        }
    }

    public static <E> void putQueue(BlockingQueue<E> fila, E item) {
        try {
            fila.put(item);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException(e);
        }
    }

    public static <E> E takeQueue(BlockingQueue<E> fila) {
        try {
            return fila.take();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException(e);
        }
    }

    public static <E> E pollQueue(BlockingQueue<E> fila) {
        return fila.poll();
    }

    public static <E> E pollQueue(BlockingQueue<E> fila, long timeout, TimeUnit unidade) {
        try {
            return fila.poll(timeout, unidade);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException(e);
        }
    }

    public static <E> boolean offerQueue(BlockingQueue<E> fila, E item) {
        return fila.offer(item);
    }

    public static void awaitLatch(CountDownLatch trava) {
        try {
            trava.await();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException(e);
        }
    }

    public static String bufferedReadLine(BufferedReader leitor) {
        try {
            return leitor.readLine();
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    public static boolean bufferedReady(BufferedReader leitor) {
        try {
            return leitor.ready();
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    public static void closeQuietly(AutoCloseable recurso) {
        try {
            recurso.close();
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    public static Thread thread(Runnable corpo) {
        Thread t = new Thread(corpo);
        t.start();
        return t;
    }

    public static Thread thread(boolean iniciar, Runnable corpo) {
        Thread t = new Thread(corpo);
        if (iniciar) t.start();
        return t;
    }

    public static Thread thread(String nome, Runnable corpo) {
        Thread t = new Thread(corpo, nome);
        t.start();
        return t;
    }

    public static Thread thread(boolean iniciar, String nome, Runnable corpo) {
        Thread t = new Thread(corpo, nome);
        if (iniciar) t.start();
        return t;
    }

    // ------------------------------------------------------------- textos
    public static String uppercase(String s) {
        return s == null ? null : s.toUpperCase(Locale.ROOT);
    }

    public static String lowercase(String s) {
        return s == null ? null : s.toLowerCase(Locale.ROOT);
    }

    public static String trim(String s) {
        return s == null ? null : s.strip();
    }

    public static String trimStart(String s) {
        if (s == null) return null;
        int i = 0;
        while (i < s.length() && Character.isWhitespace(s.charAt(i))) i++;
        return s.substring(i);
    }

    public static String trimEnd(String s) {
        if (s == null) return null;
        int i = s.length();
        while (i > 0 && Character.isWhitespace(s.charAt(i - 1))) i--;
        return s.substring(0, i);
    }

    public static String trimIndent(String s) {
        if (s == null) return null;
        String[] linhas = s.split("\n", -1);
        int minimo = Integer.MAX_VALUE;
        for (String linha : linhas) {
            if (!linha.trim().isEmpty()) {
                int n = 0;
                while (n < linha.length() && Character.isWhitespace(linha.charAt(n))) n++;
                minimo = Math.min(minimo, n);
            }
        }
        if (minimo == Integer.MAX_VALUE) minimo = 0;
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < linhas.length; i++) {
            String linha = linhas[i];
            sb.append(linha.length() >= minimo ? linha.substring(minimo) : linha);
            if (i + 1 < linhas.length) sb.append('\n');
        }
        return sb.toString();
    }

    public static String repeat(String s, int n) {
        if (n < 0) throw new IllegalArgumentException("n negativo");
        return s.repeat(n);
    }

    public static String padStart(String s, int tamanho, char preenchimento) {
        StringBuilder sb = new StringBuilder();
        for (int i = s.length(); i < tamanho; i++) sb.append(preenchimento);
        return sb + s;
    }

    public static String padStart(String s, int tamanho) {
        return padStart(s, tamanho, ' ');
    }

    public static String padEnd(String s, int tamanho, char preenchimento) {
        StringBuilder sb = new StringBuilder(s);
        for (int i = s.length(); i < tamanho; i++) sb.append(preenchimento);
        return sb.toString();
    }

    public static String padEnd(String s, int tamanho) {
        return padEnd(s, tamanho, ' ');
    }

    public static Integer toIntOrNull(String s) {
        try {
            return Integer.valueOf(s);
        } catch (NumberFormatException e) {
            return null;
        }
    }

    public static Long toLongOrNull(String s) {
        try {
            return Long.valueOf(s);
        } catch (NumberFormatException e) {
            return null;
        }
    }

    public static Double toDoubleOrNull(String s) {
        try {
            return Double.valueOf(s);
        } catch (NumberFormatException e) {
            return null;
        }
    }

    public static Boolean toBoolean(String s) {
        return s != null && s.equalsIgnoreCase("true");
    }

    public static int toInt(Object valor) {
        if (valor instanceof Number) return ((Number) valor).intValue();
        if (valor instanceof Character) return (Character) valor;
        if (valor instanceof Boolean) return (Boolean) valor ? 1 : 0;
        return Integer.parseInt(String.valueOf(valor).trim());
    }

    public static long toLong(Object valor) {
        if (valor instanceof Number) return ((Number) valor).longValue();
        if (valor instanceof Character) return (Character) valor;
        return Long.parseLong(String.valueOf(valor).trim());
    }

    public static double toDouble(Object valor) {
        if (valor instanceof Number) return ((Number) valor).doubleValue();
        if (valor instanceof Character) return (Character) valor;
        return Double.parseDouble(String.valueOf(valor).trim());
    }

    public static float toFloat(Object valor) {
        if (valor instanceof Number) return ((Number) valor).floatValue();
        return Float.parseFloat(String.valueOf(valor).trim());
    }

    public static String toStringRadix(Object valor, int base) {
        return Long.toString(toLong(valor), base);
    }

    public static List<String> split(String texto, String separador) {
        String[] partes = texto.split(Pattern.quote(separador), -1);
        return new ArrayList<>(Arrays.asList(partes));
    }

    public static List<String> split(String texto, Pattern padrao) {
        String[] partes = padrao.split(texto, -1);
        return new ArrayList<>(Arrays.asList(partes));
    }

    public static List<String> lines(String texto) {
        return new ArrayList<>(Arrays.asList(texto.split("\\R", -1)));
    }

    public static boolean matches(String texto, Pattern padrao) {
        return padrao.matcher(texto).matches();
    }

    public static boolean isBlank(String s) {
        return s != null && s.trim().isEmpty();
    }

    public static boolean isNotBlank(String s) {
        return s != null && !s.trim().isEmpty();
    }

    public static String format(String formato, Object... args) {
        return String.format(formato, args);
    }

    public static Pattern regex(String padrao) {
        return Pattern.compile(padrao);
    }

    public static char uppercaseChar(char c) {
        return Character.toUpperCase(c);
    }

    public static char lowercaseChar(char c) {
        return Character.toLowerCase(c);
    }

    public static char plusChar(char c, int n) {
        return (char) (c + n);
    }

    public static char minusChar(char c, int n) {
        return (char) (c - n);
    }

    public static int coerceAtLeast(int valor, int minimo) {
        return Math.max(valor, minimo);
    }

    public static long coerceAtLeast(long valor, long minimo) {
        return Math.max(valor, minimo);
    }

    public static double coerceAtLeast(double valor, double minimo) {
        return Math.max(valor, minimo);
    }

    public static int coerceAtMost(int valor, int maximo) {
        return Math.min(valor, maximo);
    }

    public static long coerceAtMost(long valor, long maximo) {
        return Math.min(valor, maximo);
    }

    public static double coerceAtMost(double valor, double maximo) {
        return Math.min(valor, maximo);
    }

    // ------------------------------------------------------------ utilidades
    public static void require(boolean condicao) {
        if (!condicao) throw new IllegalArgumentException("requisito falhou");
    }

    public static void require(boolean condicao, Object mensagem) {
        if (!condicao) throw new IllegalArgumentException(String.valueOf(mensagem));
    }

    public static void check(boolean condicao) {
        if (!condicao) throw new IllegalStateException("verificação falhou");
    }

    public static void check(boolean condicao, Object mensagem) {
        if (!condicao) throw new IllegalStateException(String.valueOf(mensagem));
    }

    public static RuntimeException error(Object mensagem) {
        throw new RuntimeException(String.valueOf(mensagem));
    }

    public static Object infix(String nome, Object a, Object b) {
        throw new UnsupportedOperationException("função infixa não suportada: " + nome);
    }

    @SafeVarargs
    public static <T extends Comparable<? super T>> T maxOf(T... valores) {
        if (valores.length == 0) throw new NoSuchElementException("sem valores");
        T maior = valores[0];
        for (T valor : valores) {
            if (valor.compareTo(maior) > 0) maior = valor;
        }
        return maior;
    }

    @SafeVarargs
    public static <T extends Comparable<? super T>> T minOf(T... valores) {
        if (valores.length == 0) throw new NoSuchElementException("sem valores");
        T menor = valores[0];
        for (T valor : valores) {
            if (valor.compareTo(menor) < 0) menor = valor;
        }
        return menor;
    }

    public static Object getOrDefault(Map<?, ?> mapa, Object chave, Object padrao) {
        return mapa.containsKey(chave) ? mapa.get(chave) : padrao;
    }

    public static boolean isEmpty(Object container) {
        return size(container) == 0;
    }

    public static boolean isNotEmpty(Object container) {
        return size(container) != 0;
    }

    // ---------------------------------------------------- interfaces funcionais
    @FunctionalInterface
    public interface F0<R> {
        R apply();
    }

    @FunctionalInterface
    public interface F1<A, R> {
        R apply(A a);
    }

    @FunctionalInterface
    public interface F2<A, B, R> {
        R apply(A a, B b);
    }

    @FunctionalInterface
    public interface F3<A, B, C, R> {
        R apply(A a, B b, C c);
    }

    @FunctionalInterface
    public interface Act1<A> {
        void accept(A a);
    }

    @FunctionalInterface
    public interface Act2<A, B> {
        void accept(A a, B b);
    }

    @FunctionalInterface
    public interface Act3<A, B, C> {
        void accept(A a, B b, C c);
    }

    @FunctionalInterface
    public interface Pred1<A> {
        boolean test(A a);
    }
}
