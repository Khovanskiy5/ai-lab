<script setup lang="ts">
import { computed } from "vue";

import { kibibytes, mebibytes, number, type Profile, totals } from "../model/results";

const { data } = defineProps<{
    /** Последний завершённый замер, независимо от текущих полей формы. */ data: Profile;
}>();
const summary = computed(() => totals(data.layers));
</script>
<template>
    <h3>Последний замер · {{ data.prompt }}</h3>
    <p>
        Токенов: {{ data.tokens }} · Потоков PyTorch: {{ data.threads }} · Веса всей модели:
        {{ mebibytes(data.weight_bytes) }} МиБ · KV-кэш: {{ kibibytes(summary.cache) }} КиБ
    </p>
    <h4>Выход внимания o_proj · слой {{ data.layer }}</h4>
    <p>
        Одна проекция, все токены фразы. В INT8 и INT4 квантуем только веса, вход остаётся FP32.
        Ошибка — модуль разности с выходом исходной FP32-проекции, не оценка качества ответа.
    </p>
    <div class="scroll">
        <table aria-label="Точность и время проекции">
            <thead>
                <tr>
                    <th>Формат</th>
                    <th>Время, мс</th>
                    <th>Веса, КиБ</th>
                    <th>Средняя |Δ|</th>
                    <th>Макс. |Δ|</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="row in data.formats" :key="row.format">
                    <th scope="row">{{ row.format }}</th>
                    <td>{{ "reason" in row ? row.reason : number(row.ms) }}</td>
                    <td>{{ "reason" in row ? "—" : kibibytes(row.weight_bytes) }}</td>
                    <td>{{ "reason" in row ? "—" : number(row.mae) }}</td>
                    <td>{{ "reason" in row ? "—" : number(row.max_error) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <details>
        <summary>Как сравниваем форматы</summary>
        <p>
            Медиана {{ data.repeats }} вызовов после прогрева. Приведение типов и упаковка вне
            замера. Для FP меняем тип и входа, и весов. Формат аргументов оператора PyTorch не
            гарантирует аппаратных инструкций той же разрядности.
        </p>
        <p>
            INT8: масштаб на строку (максимум модуля / 127). INT4: группы по 32 веса (максимум
            модуля / 7). Округление до ближайшего целого. Учитываем тензоры весов, масштабы и
            нулевые смещения INT4, а не экономию памяти процесса.
        </p>
    </details>
    <h4>Слои · FP32</h4>
    <p>Оценка операций во всех блоках: {{ summary.operations.toLocaleString("ru-RU") }} FLOP.</p>
    <details>
        <summary>Что измерено и как оценены операции</summary>
        <p>
            Медиана {{ data.passes }} проходов после прогрева. Таймер между входом и выходом блока
            включает заполнение KV-кэша и накладные расходы перехвата. Ввод токенов и словарная
            проекция не входят.
        </p>
        <p>
            Размеры тензоров: параметры без повторов, активация на выходе блока, ключи и значения
            после обработки фразы. Это не пик памяти. Выходы разных слоёв не суммируем.
        </p>
        <p>
            На блок: 2 × T × P + 4 × T² × D. T — токены, P — число весов в семи матрицах внимания и
            MLP, D — ширина всех голов запроса. Для QKᵀ и умножения на V считаем полный квадрат.
            Умножение и сложение — две операции. Не учитываем нормализацию, смещения, softmax и
            другие поэлементные операции.
        </p>
    </details>
    <div class="scroll">
        <table aria-label="Время, тензоры и оценка операций по слоям">
            <thead>
                <tr>
                    <th>Слой</th>
                    <th>Время, мс</th>
                    <th>Веса, МиБ</th>
                    <th>Выход, КиБ</th>
                    <th>KV, КиБ</th>
                    <th>Оценка, FLOP</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(row, index) in data.layers" :key="index">
                    <th scope="row">{{ index + 1 }}</th>
                    <td>{{ number(row.ms) }}</td>
                    <td>{{ mebibytes(row.weight_bytes) }}</td>
                    <td>{{ kibibytes(row.activation_bytes) }}</td>
                    <td>{{ kibibytes(row.kv_bytes) }}</td>
                    <td>{{ row.flops.toLocaleString("ru-RU") }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>
<style scoped src="../../../styles/tables.css"></style>
