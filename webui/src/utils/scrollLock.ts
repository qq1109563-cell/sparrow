let activeLocks = 0
let previousOverflow = ''
let previousOverscrollBehavior = ''

export function acquireScrollLock(): () => void {
  if (typeof document === 'undefined' || !document.body) return () => {}

  if (activeLocks === 0) {
    previousOverflow = document.body.style.overflow
    previousOverscrollBehavior = document.body.style.overscrollBehavior
    document.body.style.overflow = 'hidden'
    document.body.style.overscrollBehavior = 'none'
  }
  activeLocks += 1

  let released = false
  return () => {
    if (released) return
    released = true
    activeLocks = Math.max(0, activeLocks - 1)
    if (activeLocks !== 0 || !document.body) return

    document.body.style.overflow = previousOverflow
    document.body.style.overscrollBehavior = previousOverscrollBehavior
    previousOverflow = ''
    previousOverscrollBehavior = ''
  }
}
