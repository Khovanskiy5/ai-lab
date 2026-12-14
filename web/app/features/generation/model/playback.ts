import { computed, type ComputedRef, onBeforeUnmount, type Ref, ref, shallowRef } from "vue";

const interval = 450;
interface Playback {
    frame: Ref<number>;
    playing: ComputedRef<boolean>;
    pause: () => void;
    play: () => void;
}

export function playback(finish: ComputedRef<number>): Playback {
    const frame = ref(0);
    const timer = shallowRef<ReturnType<typeof setInterval>>();
    const playing = computed(() => timer.value !== undefined);
    function pause(): void {
        clearInterval(timer.value);
        timer.value = undefined;
    }
    function advance(): void {
        frame.value++;
        if (frame.value >= finish.value) {
            pause();
        }
    }
    function play(): void {
        if (playing.value) {
            pause();
            return;
        }
        frame.value = frame.value >= finish.value ? 0 : frame.value;
        timer.value = setInterval(advance, interval);
    }
    onBeforeUnmount(pause);
    return { frame, playing, pause, play };
}
