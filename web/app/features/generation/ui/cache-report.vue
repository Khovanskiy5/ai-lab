<script setup lang="ts">
import { percent } from "../../../contracts/trace";
import { type Cache, decimal } from "../model/generation";

defineProps<{
    /** Токены до добавления лидера. */ tokens: string[];
    /** Результаты трёх проходов. */ cache: Cache;
}>();
const modes = { control: "Без кэша", clean: "С KV", changed: "С обнулением" };
</script>

<template>
    <p>
        Вход в кэш: {{ tokens.length }} токенов · {{ decimal(cache.prefill_ms) }} мс ·
        {{ cache.bytes.toLocaleString("ru-RU") }} байт K и V ({{ cache.bytes / tokens.length }} на
        токен). Дописали <code>{{ cache.probe }}</code
        >. Время ниже — один проход без заполнения кэша, не среднее.
    </p>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Режим</th>
                    <th>мс</th>
                    <th>Лидер</th>
                    <th>P({{ cache.control.leader }})</th>
                    <th>Макс. |Δ логита|</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(label, key) in modes" :key="key">
                    <th scope="row">{{ label }}</th>
                    <td>{{ decimal(cache[key].ms) }}</td>
                    <td>{{ cache[key].leader }}</td>
                    <td>{{ percent(cache[key].prob) }}</td>
                    <td>{{ decimal(cache[key].delta) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <p>Разность относительно прохода без кэша. При обычном KV возможна погрешность округления.</p>
    <details>
        <summary>
            Нормы до обнуления · позиция {{ cache.position + 1 }} ·
            {{ tokens[cache.position] }}
        </summary>
        <p>
            {{ cache.norms.length }} слоёв. Форма K и V в слое:
            {{ cache.shape.join(" × ") }} (пакет, головы KV, позиции, ширина).
        </p>
        <table>
            <thead>
                <tr>
                    <th>Слой</th>
                    <th>Норма K</th>
                    <th>Норма V</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="([k, v], i) in cache.norms" :key="i">
                    <th scope="row">{{ i + 1 }}</th>
                    <td>{{ decimal(k) }}</td>
                    <td>{{ decimal(v) }}</td>
                </tr>
            </tbody>
        </table>
    </details>
</template>

<style scoped src="../../../styles/tables.css"></style>
