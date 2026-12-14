<script setup lang="ts">
import { computed, ref, watch } from "vue";

import type { Surface } from "../../model/builder";
import { CENTER, type Cursor, format, shift } from "../../model/surface";
import BuilderCurve from "./builder-curve.vue";
import SurfaceGrid from "./surface-grid.vue";
import SurfaceValues from "./surface-values.vue";

const { surface, target, weights, ...status } = defineProps<{
    /** Значения ошибки при смещении двух весов. */
    surface: Surface;
    /** Целевое слово первого примера. */
    target: string;
    /** Веса выходной строки после шага. */
    weights: number[];
    /** Нельзя запрашивать пересчёт во время другого запроса. */
    disabled: boolean;
}>();
const emit = defineEmits<{ request: [options: Record<string, unknown>] }>();

function coordinates(value: Surface): { x: number; y: number; radius: number } {
    return { x: value.axis_x, y: value.axis_y, radius: value.radius };
}
const axes = ref({ x: 0, y: 1, radius: 1 });
const texture = ref(false);
const row = ref<number>(CENTER);
const cursor = ref<Cursor>([CENTER, CENTER]);
const offsets = computed(() => [...surface.offsets].reverse());
function center(): void {
    row.value = CENTER;
    cursor.value = [CENTER, CENTER];
}
function calculate(): void {
    const { x, y, radius } = axes.value;
    if (!status.disabled && x !== y) {
        emit("request", { operation: "surface", axis_x: x, axis_y: y, radius });
    }
}
watch(
    () => surface,
    (next) => {
        axes.value = coordinates(next);
        center();
    },
    { immediate: true },
);
const dimensions = ["x", "y"] as const;
</script>

<template>
    <div class="landscape">
        <h3>Если изменить два веса</h3>
        <p>
            Строка «{{ target }}» в выходной матрице. В центре — текущие веса, остальные параметры
            неизменны. Каждая клетка показывает ошибку на всех фразах без dropout. Саму модель карта
            не меняет.
        </p>
        <form class="row" @submit.prevent="calculate">
            <label v-for="axis in dimensions" :key="axis">
                {{ axis.toUpperCase() }}
                <select v-model="axes[axis]" :aria-label="`Координата ${axis.toUpperCase()}`">
                    <option v-for="i in weights.length" :key="i" :value="i - 1">{{ i - 1 }}</option>
                </select>
            </label>
            <label
                >Радиус
                <select v-model="axes.radius">
                    <option v-for="n in [0.01, 0.1, 0.5, 1, 2]" :key="n" :value="n">
                        {{ `±${format(n)}` }}
                    </option>
                </select>
            </label>
            <button type="submit" :aria-disabled="status.disabled || axes.x === axes.y">
                Пересчитать
            </button>
            <label><input v-model="texture" type="checkbox" /> Штриховка</label>
            <small v-if="axes.x === axes.y">Выберите разные координаты.</small>
        </form>
        <p>
            X = w[{{ surface.axis_x }}] = {{ format(weights[surface.axis_x]) }} · Y = w[{{
                surface.axis_y
            }}] = {{ format(weights[surface.axis_y]) }}
        </p>
        <div class="panes">
            <SurfaceGrid
                v-model:row="row"
                v-model:cursor="cursor"
                :surface="surface"
                :offsets="offsets"
                :texture="texture"
            />
            <div>
                <h3>Сечение при Δy = {{ shift(offsets[row]) }}</h3>
                <p>Нажмите клетку, чтобы пройти по её строке. По горизонтали меняется только X.</p>
                <BuilderCurve
                    :values="surface.losses[row] ?? []"
                    axis="Δx"
                    :offsets="surface.offsets"
                />
                <button type="button" :disabled="row === CENTER" @click="center">
                    Через центр
                </button>
            </div>
        </div>
        <SurfaceValues :surface="surface" :offsets="offsets" />
    </div>
</template>

<style scoped>
.panes {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
    gap: 20px;
}
.panes > * {
    min-width: 0;
}
</style>
