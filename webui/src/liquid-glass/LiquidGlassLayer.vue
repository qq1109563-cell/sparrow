<script setup lang="ts">
// Vue 3 port of Liquid Glass UI's GlassLayer (MIT — https://github.com/bilalgursen/liquid-glass).
// Renders real WebGL2 SDF refraction, specular rim lighting, pointer light, spring swell, and gel pull
// on a single shared engine, with seamless CSS fallback when WebGL2 is unavailable or disabled.
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ui } from '@/stores/ui'
import type { GlassPart, GlassView, Rgb, Spring } from './engine'
import type { GlassMaterial, GlassSurface } from './surface'
import {
  acquireClearLensBudget,
  loadLiquidGlassRuntime,
  onGlassInvalidate,
  prefersReducedMotion,
  releaseClearLensBudget,
  shouldEnableWebGLGlass,
} from './runtime'

export interface LiquidGlassLayerProps {
  material?: GlassMaterial
  surface?: GlassSurface
  floating?: boolean
  tint?: number
  blur?: number
  amount?: number
  swell?: boolean
  pull?: boolean
  flash?: number
  disabled?: boolean
  except?: string
  backdrop?: string
}

const props = withDefaults(defineProps<LiquidGlassLayerProps>(), {
  material: 'clear',
  surface: 'hybrid',
  floating: false,
  tint: 0.6,
  blur: 0,
  amount: 0.5,
  swell: true,
  pull: true,
  flash: 0,
  disabled: false,
})

const canvasRef = ref<HTMLCanvasElement | null>(null)
const lensId = Symbol('liquid-glass-lens')

const PRESS_SCALE = 1.065
const HOVER_SCALE = 1.032
const HOVER_GROW = 0.065
const MAX_GROW_PX = 5
const SETTLE_AFTER = 120

let activeCleanup: (() => void) | null = null
let mountToken = 0

function teardown(): void {
  mountToken++
  if (activeCleanup) {
    const fn = activeCleanup
    activeCleanup = null
    fn()
  }
  releaseClearLensBudget(lensId)
}

async function setup(): Promise<void> {
  teardown()
  const token = ++mountToken
  if (props.disabled) return
  if (!shouldEnableWebGLGlass(ui.glassMode)) return

  const canvas = canvasRef.value
  const host = canvas?.parentElement
  if (!canvas || !host) return

  const isClear = props.material === 'clear'
  if (isClear && !acquireClearLensBudget(lensId)) return

  const runtime = await loadLiquidGlassRuntime()
  if (token !== mountToken || !runtime) {
    releaseClearLensBudget(lensId)
    return
  }

  const { engineMod, snapshotMod, surfaceMod } = runtime
  const engine = engineMod.getGlassEngine()
  const ctx = canvas.getContext('2d')
  if (!engine || !ctx) {
    releaseClearLensBudget(lensId)
    return
  }

  const {
    DESIGN_HEIGHT,
    PULL,
    SPRINGS,
    clamp,
    cohesionSoftness,
    lerp,
    mixRgb,
    rgbCss,
    stepSpring,
    surfaceColorOf,
  } = engineMod
  const { drawAround, drawDom, isSame, noting } = snapshotMod
  const { FROSTED, faceOf } = surfaceMod

  let ready = false
  let w = 0
  let h = 0
  let corner: number | null = null
  let corners: [number, number, number, number] | null = null
  let hovered = false
  let pressed = false
  let unpaintable = false
  let sampled = false
  let colorT = 1
  let darkGlass = false
  let surfaceRgb: Rgb = [1, 1, 1]
  let color: [Rgb, Rgb] = [[1, 1, 1], [1, 1, 1]]
  let border: [Rgb, Rgb] | null = null
  let unstretched = ''
  let unstretchedAt = ''

  const press: Spring = { x: 0, v: 0 }
  const scale: Spring = { x: 1, v: 0 }
  const growX: Spring = { x: 0, v: 0 }
  const growY: Spring = { x: 0, v: 0 }

  const page = {
    canvas: document.createElement('canvas'),
    ctx: null as CanvasRenderingContext2D | null,
    key: '',
    size: '',
    read: '',
    fill: '',
    at: 0,
    lx: 0,
    ly: 0,
    sx: 0,
    sy: 0,
    a: 1,
    d: 1,
    e: 0,
    f: 0,
    stale: true,
    scrolled: false,
    timer: 0,
    notes: [] as unknown[],
    others: 0,
    taken: 0,
  }

  const maxScale = () => Math.min(1 + MAX_GROW_PX / Math.max(w, 1), 1 + MAX_GROW_PX / Math.max(h, 1))
  const reducedMotion = () => prefersReducedMotion()
  const isDisabled = () => props.disabled || host.matches(":disabled, [aria-disabled='true']")

  const view: GlassView = {
    canvas,
    ctx,
    dirty: true,
    repaint: false,
    visible: true,
    button: props.swell || undefined,
    flash: !props.swell && props.flash ? clamp(props.flash) : undefined,
    pull: props.swell && props.pull && !reducedMotion(),
    grow: 1,
    step: (dt: number, still: boolean) => {
      if (still || !props.swell || reducedMotion()) {
        press.x = growX.x = growY.x = press.v = growX.v = growY.v = 0
        scale.x = 1
        view.grow = 1
        if (colorT !== 1) view.dirty = true
        colorT = 1
        return false
      }
      const down = pressed || (props.swell && view.held === true)
      const hov = hovered ? 1 : 0
      const sTarget = down
        ? Math.min(PRESS_SCALE, maxScale())
        : hov
          ? Math.min(HOVER_SCALE, maxScale())
          : 1
      const a = stepSpring(press, down ? 1 : 0, SPRINGS.press, dt)
      const b = stepSpring(growX, hov, SPRINGS.hoverX, dt)
      const c = stepSpring(growY, hov, SPRINGS.hoverY, dt)
      const d = stepSpring(scale, sTarget, SPRINGS.press, dt)
      view.grow = scale.x
      const fading = 1 - colorT > 0.004
      colorT = fading ? colorT + (1 - colorT) * Math.min(1, dt * 14) : 1
      return a || b || c || d || fading
    },
    lens: (refresh) => {
      if (refresh) {
        w = host.offsetWidth
        h = host.offsetHeight
        const st = getComputedStyle(host)
        const pxOf = (r: string) => (r.endsWith('%') ? (Math.min(w, h) * parseFloat(r)) / 100 : parseFloat(r) || 0)
        const px = pxOf(st.borderTopLeftRadius)
        corner = px >= Math.min(w, h) / 2 - 0.5 ? null : px
        const four: [number, number, number, number] = [
          px,
          pxOf(st.borderTopRightRadius),
          pxOf(st.borderBottomRightRadius),
          pxOf(st.borderBottomLeftRadius),
        ]
        corners = corner !== null && four.some((r) => Math.abs(r - px) > 0.01) ? four : null

        const docDark = document.documentElement.dataset.theme === 'dark'
        const s = engine.resolveColor(surfaceColorOf(host.parentElement))
        surfaceRgb = [s[0], s[1], s[2]]

        if (isClear) {
          darkGlass = docDark
          const tc: Rgb = darkGlass ? [0, 0, 0] : [1, 1, 1]
          color = [tc, tc]
          border = null
          colorT = 1
          sampled = true
          unpaintable = false
          host.dataset.glassTone = darkGlass ? 'dark' : 'light'
        } else {
          const hadReady = 'glassReady' in host.dataset
          const prevTransition = host.style.transition
          host.style.transition = 'none'
          if (hadReady) delete host.dataset.glassReady
          const liveSt = getComputedStyle(host)
          const fill = engine.resolveColor(liveSt.backgroundColor)
          const bw = liveSt.borderTopStyle === 'solid' ? parseFloat(liveSt.borderTopWidth) || 0 : 0
          const bc = engine.resolveColor(liveSt.borderTopColor)
          const cannot = liveSt.backgroundImage !== 'none'
          if (hadReady) {
            host.dataset.glassReady = ''
            void getComputedStyle(host).backgroundColor
          }
          host.style.transition = prevTransition
          const next = mixRgb(surfaceRgb, [fill[0], fill[1], fill[2]], fill[3])
          const nextBorder: Rgb | null = bw > 0 && bc[3] > 0.02 ? mixRgb(next, [bc[0], bc[1], bc[2]], bc[3]) : null
          unpaintable = cannot || (fill[3] < 0.02 && !nextBorder)
          const nowRgb = sampled ? mixRgb(color[0], color[1], colorT) : next
          const nowBorder = sampled && border ? mixRgb(border[0], border[1], colorT) : (nextBorder ?? next)
          const changed = sampled && (nowRgb.some((v, i) => Math.abs(v - next[i]) > 0.004) || !!border !== !!nextBorder)
          color = [nowRgb, next]
          border = nextBorder ? [nowBorder, nextBorder] : null
          colorT = changed ? 0 : 1
          sampled = true
          if (changed) engine.wake()
        }
      }

      if (w < 2 || h < 2) return null
      if (unpaintable) {
        if (ready) {
          ready = false
          delete host.dataset.glassReady
        }
        return null
      }

      const p = clamp(press.x, -0.12, 1.15)
      const sc = Math.max(0.5, scale.x)
      const k = lerp(1, Math.min(PRESS_SCALE, maxScale()), p) / sc
      const grow = (h * HOVER_GROW) / sc
      const sh = Math.max(1, h)
      const hy = (h / 2) * k + grow * growY.x
      const reach = (w / 2) * k + grow * growX.x
      const px = view.pulled?.sx ?? 1
      const py = view.pulled?.sy ?? 1
      const most = px === 1 && py === 1 ? 0 : Math.max(w, h) <= PULL.smallUntil ? PULL.smallStretchMax : PULL.stretchMax
      const melt = props.swell ? Math.ceil(cohesionSoftness(h) / 4) + 3 : 0

      const face = isClear && props.surface !== 'liquid'
        ? faceOf(props.surface, w, sh, darkGlass, props.floating, props.amount)
        : undefined
      const faceRoom = face ? Math.ceil(2.5 * Math.max(FROSTED.frost, face.frost ?? 0, face.shadow.sigma)) + 2 : 0
      const besideFor = (stretch: number) => Math.max(8, faceRoom, Math.ceil(reach * (1 + stretch) - w / 2 + 2), melt)
      const aboveFor = (stretch: number) => Math.max(10, faceRoom, Math.ceil(hy * (1 + stretch) - h / 2 + 2), melt)
      const padX = besideFor(most)
      const padTop = aboveFor(most)
      const below = ((props.swell ? 22 : 11) * 1.6 + (props.swell ? 34 : 20) * 1.5) / DESIGN_HEIGHT
      const padBottom = Math.max(face ? faceRoom + face.shadow.y : Math.round(sh * Math.max(0.8, below + 0.08) + 4), padTop)
      const pullRoom = most ? { x: padX - besideFor(0), top: padTop - aboveFor(0) } : undefined

      const origin = `${padX + w / 2}px ${padTop + h / 2}px`
      const undo = px === 1 && py === 1 ? '' : `${(1 / px).toFixed(6)} ${(1 / py).toFixed(6)}`
      if (undo !== unstretched || (undo && origin !== unstretchedAt)) {
        canvas.style.transformOrigin = unstretchedAt = origin
        canvas.style.scale = unstretched = undo
      }

      const rect = host.getBoundingClientRect()
      const pc = clamp(press.x)
      const unit = sh / DESIGN_HEIGHT
      const bevel = lerp(DESIGN_HEIGHT * 0.42, 62, pc)
      const radius = corner === null ? 999 : corner * (hy / (h / 2))
      const each = corners ? (corners.map((r) => r * (hy / (h / 2))) as [number, number, number, number]) : undefined
      const own = clamp(props.tint)
      if (face?.kitLight !== undefined) face.kitLight = own

      const seen = refresh ? new Map() : undefined

      return {
        left: -padX - host.clientLeft,
        top: -padTop - host.clientTop,
        width: w + 2 * padX,
        height: h + padTop + padBottom,
        room: pullRoom,
        unit,
        cx: padX + w / 2,
        cy: padTop + h / 2,
        hx: ((w / 2) * k + grow * growX.x) * px,
        hy: hy * py,
        radius,
        corners: each,
        bodyX: 0,
        bevel: corner === null ? bevel : Math.min(bevel, (radius / unit) * 1.2),
        band: corner === null ? undefined : bevel * 0.35,
        face,
        shadow: 0.12 * lerp(0.55, 1, pc),
        shadowSoftness: 34 * lerp(0.6, 1, pc),
        shadowOffset: 22 * lerp(0.5, 1, pc),
        strength: 1,
        color: mixRgb(color[0], color[1], colorT),
        border: border ? mixRgb(border[0], border[1], colorT) : undefined,
        surface: surfaceRgb,
        edgeClear: 0.2,
        cursorLight: true,
        pointerLight: true,
        reflection: !isClear
          ? undefined
          : {
              height: sh,
              live: false,
              paint: (around, reachPx) => {
                const r = host.getBoundingClientRect()
                const box = {
                  left: r.left + (r.width - w) / 2 - padX,
                  top: r.top + (r.height - h) / 2 - padTop,
                  width: w + 2 * padX,
                  height: h + padTop + padBottom,
                }
                drawAround(around, (props.backdrop ? host.closest(props.backdrop) : null) ?? document.body, box, reachPx, {
                  skip: (el) => el === host || el.hasAttribute('data-glass-skip') || (!!props.except && el.matches(props.except)),
                  onStale: dirty,
                  seen,
                })
              },
            },
        refraction: !isClear
          ? undefined
          : {
              front: false,
              paint: (back, _front, held) => {
                back.translate(padX, padTop)
                const fill = rgbCss(surfaceRgb)
                const recoloured = fill !== page.fill
                page.fill = fill
                const root = (props.backdrop ? host.closest(props.backdrop) : null) ?? document.body
                const r = host.getBoundingClientRect()
                const lx = r.left + (r.width - w) / 2
                const ly = r.top + (r.height - h) / 2
                const target = back.canvas
                const key = `${target.width}:${target.height}:${Math.round(lx * 2)}:${Math.round(ly * 2)}:${Math.round(window.scrollX)}:${Math.round(window.scrollY)}`
                const now = performance.now()
                if (!page.ctx) page.ctx = page.canvas.getContext('2d')
                const region = { left: lx - padX, top: ly - padTop, right: lx + w + padX, bottom: ly + h + padBottom }
                const at = back.getTransform()
                const moved = key !== page.key
                const aged = now - page.at > 180
                const byScroll = page.scrolled
                page.scrolled = false
                const again = !!page.ctx && (page.stale || recoloured || moved || (aged && !byScroll))
                window.clearTimeout(page.timer)
                page.timer = 0
                let same = false
                if (page.ctx && again) {
                  page.stale = false
                  page.key = key
                  page.at = now
                  page.size = `${target.width}:${target.height}`
                  page.lx = lx
                  page.ly = ly
                  page.sx = window.scrollX
                  page.sy = window.scrollY
                  page.a = at.a
                  page.d = at.d
                  page.e = at.e
                  page.f = at.f
                  if (page.canvas.width !== target.width || page.canvas.height !== target.height) {
                    page.canvas.width = target.width
                    page.canvas.height = target.height
                  }
                  const watched = page.others < 4 || page.taken % 24 < 2
                  page.taken++
                  if (!watched) page.notes.length = 0
                  const pc2 = watched ? noting(page.ctx, page.notes as any) : page.ctx
                  pc2.setTransform(1, 0, 0, 1, 0, 0)
                  pc2.clearRect(0, 0, page.canvas.width, page.canvas.height)
                  pc2.setTransform(at.a, at.b, at.c, at.d, at.e, at.f)
                  drawDom(pc2, root, {
                    origin: { left: lx, top: ly },
                    region,
                    pinnedIn: region,
                    skip: (el) => el === host || el.hasAttribute('data-glass-skip') || (!!props.except && el.matches(props.except)),
                    onStale: () => {
                      page.stale = true
                      view.dirty = true
                      engine.wake()
                    },
                    seen,
                  })
                  same = watched && isSame()
                  if (watched) page.others = same ? 0 : page.others + 1
                }
                const news = recoloured || moved || (again && !same)
                if (news || !held) {
                  back.fillStyle = fill
                  back.fillRect(-padX, -padTop, w + 2 * padX, h + padTop + padBottom)
                  back.save()
                  back.setTransform(1, 0, 0, 1, 0, 0)
                  back.drawImage(page.canvas, 0, 0)
                  back.restore()
                }
                if (byScroll) {
                  page.timer = window.setTimeout(() => {
                    page.stale = true
                    view.repaint = true
                    engine.wake()
                  }, SETTLE_AFTER)
                }
                return news || (same && 'same')
              },
              refract: lerp(44, 37, pc),
              magnify: 0,
              dispersion: 0.12,
              blurCenter: 0.35,
              blurEdge: 2.2,
              frost: face ? 0 : own,
              blur: face ? (face.frost ?? FROSTED.frost) : props.blur,
            },
        screenX: rect.left + rect.width / 2,
        screenY: rect.top + rect.height / 2,
        scale: rect.width / Math.max(w * px, 1e-3),
      }
    },
    drawn: () => {
      if (ready) return
      ready = true
      host.dataset.glassReady = ''
    },
    lost: () => {
      delete host.dataset.glassReady
      if (!ready) delete host.dataset.glassTone
      view.grow = 1
    },
  }

  const dirty = () => {
    view.dirty = true
    engine.wake()
  }
  const invalidate = () => {
    page.stale = true
    view.dirty = true
    view.repaint = true
    engine.wake()
  }

  const onDown = () => {
    if (!props.swell || isDisabled()) return
    pressed = true
    engine.wake()
  }
  const onUp = () => {
    pressed = false
    engine.wake()
  }
  const onEnter = (e: PointerEvent) => {
    if (!props.swell || e.pointerType !== 'mouse' || isDisabled()) return
    hovered = true
    dirty()
  }
  const onLeave = () => {
    pressed = false
    hovered = false
    dirty()
  }
  const onScroll = (e: Event) => {
    if (!isClear) return
    const box = e.target instanceof Element ? e.target : null
    if (!box) page.scrolled = true
    else if (box.contains(host)) page.stale = true
    else {
      const a = box.getBoundingClientRect()
      const b = canvas.getBoundingClientRect()
      if (!(a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom)) return
    }
    view.repaint = true
    engine.wake()
  }

  host.addEventListener('pointerdown', onDown)
  host.addEventListener('pointerup', onUp)
  host.addEventListener('pointercancel', onUp)
  host.addEventListener('pointerenter', onEnter)
  host.addEventListener('pointerleave', onLeave)
  if (isClear) window.addEventListener('scroll', onScroll, { passive: true, capture: true })

  const io = new IntersectionObserver((entries) => {
    const entry = entries[entries.length - 1]
    view.visible = entry.isIntersecting
    const { width, height } = entry.boundingClientRect
    if (isClear && view.parts && !view.parts.includes('pass') && width * height * Math.min(window.devicePixelRatio || 1, 2) ** 2 >= 120_000) {
      engine.prepare((view.parts = [...view.parts, 'pass']))
    }
    dirty()
  })
  io.observe(host)

  const ro = new ResizeObserver(dirty)
  ro.observe(host)

  const mo = new MutationObserver(dirty)
  mo.observe(host, {
    attributes: true,
    attributeFilter: ['class', 'disabled', 'aria-pressed', 'aria-checked', 'aria-selected', 'aria-expanded'],
  })

  const unsubInvalidate = onGlassInvalidate(invalidate)
  window.addEventListener('sparrow:glass-invalidate', invalidate)

  const parts: GlassPart[] = []
  if (isClear && props.surface !== 'liquid') {
    parts.push('face')
    if (document.documentElement.dataset.theme === 'dark') parts.push('lit')
  }
  view.parts = parts
  engine.add(view)

  activeCleanup = () => {
    engine.remove(view)
    window.clearTimeout(page.timer)
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    io.disconnect()
    ro.disconnect()
    mo.disconnect()
    unsubInvalidate()
    window.removeEventListener('sparrow:glass-invalidate', invalidate)
    host.removeEventListener('pointerdown', onDown)
    host.removeEventListener('pointerup', onUp)
    host.removeEventListener('pointercancel', onUp)
    host.removeEventListener('pointerenter', onEnter)
    host.removeEventListener('pointerleave', onLeave)
    if (isClear) window.removeEventListener('scroll', onScroll, { capture: true })
    delete host.dataset.glassReady
    delete host.dataset.glassTone
    canvas.style.scale = ''
  }
}

onMounted(() => {
  void setup()
})

watch(
  () => [props.material, props.surface, props.floating, props.disabled, props.swell, props.pull, props.flash, ui.glassMode, ui.dark] as const,
  () => {
    void setup()
  },
)

onBeforeUnmount(() => {
  teardown()
})
</script>

<template>
  <canvas
    ref="canvasRef"
    class="lg-canvas"
    aria-hidden="true"
  />
</template>

<style scoped>
.lg-canvas {
  position: absolute;
  z-index: -1;
  max-width: none;
  pointer-events: none;
  width: 0;
  height: 0;
}
</style>
