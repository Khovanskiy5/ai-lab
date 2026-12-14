<script setup lang="ts">
import { computed } from "vue";

import { decimal, type WeightResult } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import { type Baseline, compare, type Observation, type Settings } from "../model/experiment";
import WeightComparison from "./weight-comparison.vue";

const { weight, submitted, baseline } = defineProps<{
    /** Расчёт с изменённым весом. */
    weight: WeightResult;
    /** Настройки на момент запроса. */
    submitted: Settings;
    /** Зафиксированный результат для первой фразы. */
    baseline: Baseline | undefined;
}>();
const emit = defineEmits<{ pin: [weight: WeightResult]; observe: [target: Observation] }>();
const comparison = computed(() => compare(baseline, weight, submitted));
function observe(): void {
    emit("observe", { layer: submitted.layer, neuron: weight.column, text: submitted.prompt });
}
function pin(): void {
    emit("pin", weight);
}
</script>

<template>
    <h3>
        Вес [{{ weight.row }}, {{ weight.column }}] · {{ decimal(weight.weight) }} →
        {{ decimal(weight.weight * weight.factor) }}
    </h3>
    <div class="stages">
        <div class="stage">
            <b>1. Один вклад</b><small>Нейрон №{{ weight.column }} × вес</small
            ><span>{{ decimal(weight.activation) }} × ({{ decimal(weight.weight) }})</span
            ><strong
                >{{ decimal(weight.activation * weight.weight) }} →
                {{ decimal(weight.activation * weight.weight * weight.factor) }}</strong
            >
        </div>
        <div class="stage">
            <b>2. Сумма 4 864 вкладов</b><small>Координата {{ weight.row }} на выходе MLP</small
            ><strong>{{ decimal(weight.original) }} → {{ decimal(weight.changed) }}</strong>
        </div>
        <div class="stage">
            <b>3. Прогноз всей модели</b><small>Вероятность {{ weight.target }}</small
            ><strong>{{ percent(weight.before) }} → {{ percent(weight.after) }}</strong
            ><span>Лидер: {{ weight.target }} → {{ weight.leader }}</span>
        </div>
    </div>
    <p>
        Модель применяет один и тот же вес ко всем позициям. Первые два шага показывают последнюю
        позицию. Третий учитывает весь последующий расчёт. Изменение:
        {{ decimal(100 * (weight.after - weight.before)) }} п. п. Веса на диске и в памяти не
        перезаписываются.
    </p>
    <div class="row">
        <button type="button" @click="pin">Зафиксировать координаты</button>
        <button type="button" @click="observe">Наблюдать этот нейрон в отладчике</button>
    </div>
    <p v-if="comparison.length === 0">
        Зафиксируйте координаты и замените одно слово. Вес останется тем же, но вход и его вклад
        могут измениться.
    </p>
    <template v-else>
        <h3>Один и тот же вес до вмешательства</h3>
        <p v-if="comparison.length === 1">
            Первая фраза сохранена. Измените её в поле выше и снова нажмите «Проверить вес», не
            меняя слой и координаты.
        </p>

        <WeightComparison :comparison="comparison" :weight="weight.weight" />
    </template>
</template>
