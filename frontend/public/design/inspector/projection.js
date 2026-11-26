import { materials } from "./material.js"
import { identifyLayers } from "./drawing.js"

const circle = 2 * Math.PI

function rim(ctx, basis, layer, x, y, scale) {
  if (!layer.thickness) return
  for (const [radius, inner] of [[layer.radius, false], [layer.bore, true]]) {
    const steps = 72
    for (let i = 0; i < steps; i++) {
      const t = i / steps * circle
      const next = (i + 1) / steps * circle
      const sine = Math.sin((t + next) / 2)
      if (inner ? sine > .02 : sine < -.02) continue
      const point = (angle, z) => {
        const u = radius * Math.cos(angle)
        const v = radius * Math.sin(angle)
        return [x + scale * (basis.a * u + basis.c * v + basis.nx * z),
          y + scale * (basis.b * u + basis.d * v + basis.ny * z)]
      }
      const tone = 133 + 71 * (1 - sine)
      ctx.fillStyle = "rgb(" + [tone, tone + 2, tone + 5].map(Math.round).join(" ") + ")"
      ctx.beginPath()
      ctx.moveTo(...point(t, layer.height))
      ctx.lineTo(...point(next + .001, layer.height))
      ctx.lineTo(...point(next + .001, layer.height - layer.thickness))
      ctx.lineTo(...point(t, layer.height - layer.thickness))
      ctx.closePath()
      ctx.fill()
    }
  }
}

function outline(ctx, size, color) {
  ctx.strokeStyle = color
  ctx.lineWidth = .0035
  ctx.beginPath()
  ctx.arc(0, 0, size, 0, circle)
  ctx.stroke()
}

function shadow(ctx, x, y, radius, opacity) {
  ctx.save()
  ctx.translate(x, y)
  ctx.scale(radius, radius * .18)
  const fade = ctx.createRadialGradient(0, 0, 0, 0, 0, 1)
  fade.addColorStop(0, "rgb(40 35 19 / " + opacity + ")")
  fade.addColorStop(.52, "rgb(40 35 19 / " + opacity * .6 + ")")
  fade.addColorStop(1, "rgb(40 35 19 / 0%)")
  ctx.fillStyle = fade
  ctx.fillRect(-1, -1, 2, 2)
  ctx.restore()
}

export function drawDisc(ctx, width, height, diameter, orbit, pitch, split, labels) {
  const skin = materials()
  const tilt = -.28 + .27 * Math.sin(orbit)
  const cos = Math.cos(tilt)
  const sin = Math.sin(tilt)
  const face = Math.sin(pitch)
  const normal = Math.cos(pitch)
  const basis = { a: cos, b: sin, c: -sin * face, d: cos * face, nx: sin * normal, ny: -cos * normal }
  const layers = [
    { image: skin.base, radius: 1, bore: .125, height: -.025 - .77 * split, thickness: .025 },
    { image: skin.recording, radius: .991, bore: .286, height: .001, thickness: .004 },
    { image: skin.print, radius: .985, bore: .286, height: .009 + .77 * split, thickness: 0 },
  ]
  const sx = Math.hypot(basis.a, basis.c)
  const sy = Math.hypot(basis.b, basis.d)
  const left = Math.min(...layers.map(part => part.height * basis.nx - part.radius * sx))
  const right = Math.max(...layers.map(part => part.height * basis.nx + part.radius * sx))
  const top = Math.min(...layers.map(part => part.height * basis.ny - part.radius * sy))
  const bottom = Math.max(...layers.map(part => part.height * basis.ny + part.radius * sy))
  const ratio = diameter / 150
  const annotate = width >= 420 && labels.length === 3 && labels.every(Boolean)
  const widthRatio = annotate ? .87 - .32 * split : .87
  const size = ratio * Math.min(width * widthRatio / (right - left), height * .91 / (bottom - top))
  const x = width * .5 - (left + right) * size / 2
  const y = height * .49 - (top + bottom) * size / 2
  ctx.clearRect(0, 0, width, height)
  shadow(ctx, x + size * .11, y + bottom * size + height * .022, size * .83, .32 - split * .09)
  for (const layer of layers) {
    rim(ctx, basis, layer, x, y, size)
    ctx.save()
    ctx.translate(x + size * basis.nx * layer.height, y + size * basis.ny * layer.height)
    ctx.transform(basis.a * size, basis.b * size, basis.c * size, basis.d * size, 0, 0)
    ctx.rotate(orbit)
    const r = layer.radius
    ctx.drawImage(layer.image, -r, -r, r * 2, r * 2)
    if (layer.image !== skin.print) {
      outline(ctx, r * .996, "#f1eeedf0")
      outline(ctx, layer.bore, "#89929c")
    }
    ctx.restore()
  }
  if (annotate && split > .8) {
    const point = (u, v, layer) => ({
      x: x + size * (basis.a * u + basis.c * v + basis.nx * layer.height),
      y: y + size * (basis.b * u + basis.d * v + basis.ny * layer.height),
    })
    identifyLayers(ctx, width, height, labels, [
      point(-.52, .12, layers[2]),
      point(.70, .66, layers[1]),
      point(-.58, .73, layers[0]),
    ], (split - .8) / .2)
  }
}
