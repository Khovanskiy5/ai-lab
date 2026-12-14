<script setup lang="ts">
import type { Arrow } from "../../../contracts/geometry";
import { decimal } from "../../../contracts/lab";

const yaw = defineModel<number>("yaw", { required: true });
const pitch = defineModel<number>("pitch", { required: true });
defineProps<{
    /** Подписи и координаты отображённых векторов. */
    arrows: Arrow[];
}>();
const emit = defineEmits<{ resetView: [] }>();
function reset(): void {
    emit("resetView");
}
</script>
<template>
    <div class="row key">
        <span v-for="r in arrows" :key="r.label"
            ><span aria-hidden="true" :class="r.style">─</span>{{ r.label }}</span
        >
    </div>
    <div class="row">
        <label>Поворот <input v-model.number="yaw" type="range" min="-180" max="180" /></label
        ><label>Наклон <input v-model.number="pitch" type="range" min="-90" max="90" /></label
        ><button type="button" class="link" @click="reset">Сбросить вид</button>
    </div>
    <details>
        <summary>Координаты стрелок в проекции</summary>
        <p v-for="r in arrows" :key="r.label">
            {{ r.label }}: ({{ r.from.map(decimal).join("; ") }}) → ({{
                r.to.map(decimal).join("; ")
            }})
        </p>
    </details>
</template>
<style scoped>
.key {
    font-size: 1rem;
    margin-block: 0.5rem;
}

.key span span {
    display: inline-block;
    inline-size: 1.5rem;
    block-size: 0;
    overflow: hidden;
    border-block-start: 3px solid;
    margin-inline-end: 0.375rem;
    vertical-align: middle;
}

.state {
    color: var(--color-bar);
}

.key .attention {
    color: var(--color-attention);
    border-block-start-style: dashed;
}

.key .mlp {
    color: var(--color-mlp);
    border-block-start-style: dotted;
}

.result {
    color: var(--color-ink);
}

label {
    display: flex;
    align-items: center;
    gap: 0.375rem;
}

input {
    inline-size: 6.5625rem;
}
</style>
