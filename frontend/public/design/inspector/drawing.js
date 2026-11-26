export function identifyLayers(ctx, width, height, labels, pins, opacity) {
  const margin = Math.min(48, width * .055)
  const textWidth = width * .22 - margin
  ctx.save()
  ctx.globalAlpha = Math.min(1, opacity)
  ctx.font = "500 12px Onest, sans-serif"
  ctx.textBaseline = "bottom"
  for (const [index, pin] of pins.entries()) {
    const onLeft = index !== 1
    const end = onLeft ? margin : width - margin
    const length = Math.min(textWidth, ctx.measureText(labels[index]).width) + 9
    const bend = onLeft ? end + length : end - length
    const lineY = [Math.min(pin.y - 10, height * .23), height * .50, Math.min(height * .80, pin.y + height * .10)][index]
    ctx.beginPath()
    ctx.moveTo(pin.x, pin.y)
    ctx.lineTo(bend, lineY)
    ctx.lineTo(end, lineY)
    ctx.lineWidth = .85
    ctx.strokeStyle = "#736d5e"
    ctx.stroke()
    ctx.beginPath()
    ctx.arc(pin.x, pin.y, 2.35, 0, Math.PI * 2)
    ctx.fillStyle = "#eee4cb"
    ctx.fill()
    ctx.strokeStyle = "#332f28"
    ctx.stroke()
    ctx.textAlign = onLeft ? "left" : "right"
    ctx.fillStyle = "#38362d"
    ctx.fillText(labels[index], end, lineY - 4, textWidth)
  }
  ctx.restore()
}
