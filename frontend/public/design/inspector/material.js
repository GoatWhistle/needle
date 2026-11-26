const edge = 512
const size = edge * 2
const circle = Math.PI * 2

function annulus(ctx, outer, bore) {
  ctx.beginPath()
  ctx.arc(0, 0, outer, 0, circle)
  ctx.arc(0, 0, bore, 0, circle, true)
}

function surface(draw) {
  const canvas = document.createElement("canvas")
  canvas.width = canvas.height = size
  const ctx = canvas.getContext("2d")
  ctx.translate(edge, edge)
  draw(ctx)
  return canvas
}

function coat(ctx, color, outer, bore) {
  annulus(ctx, outer, bore)
  ctx.fillStyle = color
  ctx.fill()
}

function facet(ctx, stops, angle = -.65) {
  const light = ctx.createConicGradient(angle, 0, 0)
  for (const [offset, color] of stops) light.addColorStop(offset, color)
  return light
}

function engrave(ctx, radius, tone, thickness = 1) {
  ctx.beginPath()
  ctx.arc(0, 0, radius, 0, circle)
  ctx.strokeStyle = tone
  ctx.lineWidth = thickness
  ctx.stroke()
}

function substrate(ctx) {
  coat(ctx, facet(ctx, [
    [0, "#b4b8bca8"], [.15, "#ece8f3a8"], [.24, "#d6eaeea3"],
    [.33, "#6b7a8794"], [.42, "#e8e3dab5"], [.51, "#c6d0cf81"],
    [.65, "#faf7fab3"], [.79, "#8e919c83"], [.87, "#d4d5cdc4"], [1, "#b4b8bca8"],
  ]), edge - 1, edge * .125)
  engrave(ctx, edge * .173, "#f8fdffe8", 4)
  engrave(ctx, edge * .238, "#627279a0", 2)
  engrave(ctx, edge * .29, "#f1f6f6dc", 3)
  engrave(ctx, edge - 4, "#edf7f7e0", 4)
}

function recording(ctx) {
  coat(ctx, facet(ctx, [
    [0, "#7a7e83"], [.067, "#92949d"], [.104, "#bac8df"], [.132, "#e5f1f5"],
    [.155, "#bebada"], [.183, "#b4999d"], [.214, "#e3d6af"], [.243, "#dee7d8"],
    [.274, "#9aa6a8"], [.356, "#f7f4eb"], [.43, "#acb0b7"], [.502, "#777d85"],
    [.566, "#9f9ca5"], [.612, "#d4c6de"], [.641, "#c6e5ed"], [.672, "#e8edcc"],
    [.699, "#c4b4aa"], [.732, "#adaab8"], [.797, "#eef0eb"], [.872, "#c4c7c4"],
    [.945, "#777c7c"], [1, "#7a7e83"],
  ]), edge - 3, edge * .289)
  for (let radius = edge * .311; radius < edge - 12; radius += 3.4) {
    engrave(ctx, radius, "rgb(50 54 69 / 9%)", 1)
  }
  engrave(ctx, edge * .307, "#ffffffb8", 3)
  engrave(ctx, edge * .334, "#4c546366", 2)
  engrave(ctx, edge - 10, "#ffffff95", 3)
}

function printed(ctx) {
  annulus(ctx, edge - 8, edge * .29)
  ctx.clip("evenodd")
  ctx.fillStyle = "rgba(241, 245, 252, .09)"
  ctx.fillRect(-edge, -edge, size, size)
  ctx.save()
  ctx.beginPath()
  ctx.moveTo(-edge, -edge * .23)
  ctx.lineTo(edge, -edge * .55)
  ctx.lineTo(edge, edge)
  ctx.lineTo(-edge, edge)
  ctx.closePath()
  ctx.clip()
  const ink = ctx.createLinearGradient(-edge, -edge, edge * .35, edge)
  ink.addColorStop(0, "#a50f2d")
  ink.addColorStop(.52, "#860020")
  ink.addColorStop(1, "#56091e")
  ctx.fillStyle = ink
  ctx.fillRect(-edge, -edge, size, size)
  for (const r of [.89, .915]) {
    ctx.beginPath()
    ctx.arc(0, 0, edge * r, -.88, 1.49)
    ctx.strokeStyle = "#f1c1d088"
    ctx.lineWidth = 1.8
    ctx.stroke()
  }
  if (wordmark) ctx.drawImage(wordmark, -edge * .52, edge * .29, edge * 1.04, edge * .288)
  ctx.fillStyle = "#fff3f4"
  ctx.textAlign = "center"
  ctx.font = "500 30px monospace"
  ctx.fillText("CD-ROM", 0, edge * .75)
  ctx.restore()
  engrave(ctx, edge * .304, "#eeebe880", 2)
}

let base
let recordingLayer
let print
let wordmark
let loadingLogo

export function loadWordmark() {
  if (!loadingLogo) {
    const image = new Image()
    image.src = "/brand/wordmark-dark.svg"
    loadingLogo = image.decode().then(() => {
      const canvas = document.createElement("canvas")
      canvas.width = 960
      canvas.height = 266
      const ctx = canvas.getContext("2d")
      ctx.drawImage(image, 0, 0, canvas.width, canvas.height)
      ctx.globalCompositeOperation = "source-in"
      ctx.fillStyle = "#fff"
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      wordmark = canvas
      print = undefined
    }).catch(() => {})
  }
  return loadingLogo
}

export function materials() {
  base ??= surface(substrate)
  recordingLayer ??= surface(recording)
  print ??= surface(printed)
  return { base, recording: recordingLayer, print }
}
