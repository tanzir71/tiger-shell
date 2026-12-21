.pragma library

// Desk windows and Plasma run in separate processes. Round only the final size.
function grow(size, scale, ceiling) {
    return hold(Math.round(size * scale), ceiling)
}

function hold(size, ceiling) {
    return ceiling === undefined ? size : Math.min(size, ceiling)
}
