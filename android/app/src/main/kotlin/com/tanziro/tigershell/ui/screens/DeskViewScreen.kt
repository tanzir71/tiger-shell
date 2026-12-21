/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.view.WindowManager
import androidx.annotation.DrawableRes
import androidx.annotation.StringRes
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.desk.ScreenCoordMapper
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerLargeCard
import com.tanziro.tigershell.ui.kit.TigerPageHeader
import com.tanziro.tigershell.ui.kit.TigerWideButton
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale
import com.tanziro.tigershell.view.DeskViewPhase
import com.tanziro.tigershell.view.DeskViewUiState
import kotlin.math.roundToInt

private enum class ViewTool {
    POINT,
    ZOOM,
}

@Composable
fun DeskViewScreen(
    state: DeskViewUiState,
    onPress: (button: String, xFraction: Double, yFraction: Double) -> Unit,
    onOpenType: () -> Unit,
    onReconnect: () -> Unit,
    onDone: () -> Unit,
    onBackgrounded: () -> Unit = onDone,
    secureWindow: Boolean = true,
    initialZoom: Float = 1f,
    initialPanXFraction: Float = 0f,
    initialPanYFraction: Float = 0f,
    previewCanvasContent: (@Composable (zoom: Float, panX: Float, panY: Float) -> Unit)? = null,
    previewOverviewContent: (@Composable () -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val bn = isBanglaLocale()
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current

    // Keep live viewer frames out of Android recents and system screenshots
    if (secureWindow) {
        DisposableEffect(context) {
            val activity = context.findActivity()
            activity?.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
            onDispose {
                activity?.window?.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
            }
        }
    }

    // Clear frames immediately when leaving the foreground
    DisposableEffect(lifecycleOwner) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE || event == Lifecycle.Event.ON_STOP) {
                onBackgrounded()
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    var zoom by remember { mutableFloatStateOf(initialZoom.coerceIn(1f, 4f)) }
    var panX by remember { mutableFloatStateOf(0f) }
    var panY by remember { mutableFloatStateOf(0f) }
    var initializedPan by remember { mutableStateOf(false) }
    var activeTool by remember {
        mutableStateOf(if (initialZoom > 1.05f) ViewTool.ZOOM else ViewTool.POINT)
    }
    var viewportSize by remember { mutableStateOf(IntSize.Zero) }

    val isZoomed = zoom > 1.05f
    val isSlow = state.transport == TransportKind.BLUETOOTH || state.intervalSeconds >= 4

    val statusText = when (state.phase) {
        DeskViewPhase.PENDING -> stringResource(R.string.view_status_pending)
        DeskViewPhase.STOPPED -> stringResource(R.string.view_status_stopped)
        DeskViewPhase.IDLE, DeskViewPhase.ACTIVE -> when {
            isZoomed -> {
                val pct = (zoom * 100f).roundToInt()
                val res = if (isSlow) R.string.view_status_zoom_bt else R.string.view_status_zoom_wifi
                LocaleDigits.localize(stringResource(res, pct), bn)
            }
            isSlow -> stringResource(R.string.view_status_bt)
            else -> stringResource(R.string.view_status_wifi)
        }
    }
    val statusDot = when (state.phase) {
        DeskViewPhase.ACTIVE, DeskViewPhase.PENDING -> colours.stateOk
        else -> colours.textTertiary
    }

    val imgW = if (state.frameWidth > 0) state.frameWidth else 1280
    val imgH = if (state.frameHeight > 0) state.frameHeight else 800

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow),
    ) {
        TigerPageHeader(
            title = stringResource(R.string.view_title),
            statusText = statusText,
            statusDotColour = statusDot,
        )

        Box(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            contentAlignment = Alignment.Center,
        ) {
            when (state.phase) {
                DeskViewPhase.PENDING -> {
                    TigerLargeCard {
                        BasicText(
                            text = stringResource(R.string.view_status_pending),
                            style = TigerTheme.type.cardTitle.copy(color = colours.textPrimary),
                        )
                        Spacer(Modifier.height(10.dp))
                        BasicText(
                            text = stringResource(R.string.view_pending_body),
                            style = TigerTheme.type.cardBody.copy(color = colours.textSecondary),
                        )
                    }
                }

                DeskViewPhase.STOPPED -> {
                    Column(
                        modifier = Modifier.fillMaxWidth(),
                        verticalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        TigerLargeCard {
                            BasicText(
                                text = stringResource(R.string.view_status_stopped),
                                style = TigerTheme.type.cardTitle.copy(color = colours.textPrimary),
                            )
                            if (!state.statusNote.isNullOrBlank()) {
                                Spacer(Modifier.height(10.dp))
                                BasicText(
                                    text = state.statusNote,
                                    style = TigerTheme.type.cardBody.copy(color = colours.textSecondary),
                                )
                            }
                        }
                        if (state.canReconnect) {
                            TigerWideButton(
                                text = stringResource(R.string.view_reconnect),
                                onClick = onReconnect,
                                primary = true,
                            )
                        }
                    }
                }

                DeskViewPhase.IDLE, DeskViewPhase.ACTIVE -> {
                    if (isZoomed) {
                        // X11.2: Zoomed viewport (358x570) with bottom-right 96x60 overview
                        Box(
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(570.dp)
                                .clip(RoundedCornerShape(10.dp))
                                .background(Color(0xFF0A0C0F))
                                .clipToBounds()
                                .onSizeChanged { sz ->
                                    viewportSize = sz
                                    if (!initializedPan && sz.width > 0 && sz.height > 0) {
                                        initializedPan = true
                                        panX = initialPanXFraction * sz.width
                                        panY = initialPanYFraction * sz.height
                                    }
                                }
                                .pointerInput(imgW, imgH) {
                                    detectTransformGestures { _, pan, gestureZoom, _ ->
                                        val nextZoom = (zoom * gestureZoom).coerceIn(1f, 4f)
                                        val (cx, cy) = ScreenCoordMapper.clampPan(
                                            panX + pan.x,
                                            panY + pan.y,
                                            viewportSize.width.toFloat(),
                                            viewportSize.height.toFloat(),
                                            imgW,
                                            imgH,
                                            nextZoom,
                                        )
                                        zoom = nextZoom
                                        panX = cx
                                        panY = cy
                                        if (zoom <= 1.05f) activeTool = ViewTool.POINT
                                    }
                                }
                                .pointerInput(state.frameId, activeTool, zoom, panX, panY, viewportSize) {
                                    detectTapGestures(
                                        onTap = { pos ->
                                            if (activeTool == ViewTool.POINT) {
                                                ScreenCoordMapper.mapViewportTapToImageFraction(
                                                    pos.x,
                                                    pos.y,
                                                    viewportSize.width.toFloat(),
                                                    viewportSize.height.toFloat(),
                                                    imgW,
                                                    imgH,
                                                    zoom,
                                                    panX,
                                                    panY,
                                                )?.let { (fx, fy) -> onPress("left", fx, fy) }
                                            }
                                        },
                                        onLongPress = { pos ->
                                            if (activeTool == ViewTool.POINT) {
                                                ScreenCoordMapper.mapViewportTapToImageFraction(
                                                    pos.x,
                                                    pos.y,
                                                    viewportSize.width.toFloat(),
                                                    viewportSize.height.toFloat(),
                                                    imgW,
                                                    imgH,
                                                    zoom,
                                                    panX,
                                                    panY,
                                                )?.let { (fx, fy) -> onPress("right", fx, fy) }
                                            }
                                        },
                                    )
                                },
                        ) {
                            val bmp = state.frameBitmap
                            if (bmp != null) {
                                Image(
                                    bitmap = bmp.asImageBitmap(),
                                    contentDescription = stringResource(R.string.view_title),
                                    contentScale = ContentScale.Fit,
                                    modifier = Modifier
                                        .fillMaxSize()
                                        .graphicsLayer(
                                            scaleX = zoom,
                                            scaleY = zoom,
                                            translationX = panX,
                                            translationY = panY,
                                        ),
                                )
                            } else if (previewCanvasContent != null) {
                                previewCanvasContent(zoom, panX, panY)
                            }

                            // X11.2 Overview mini-map (96x60 r6 #0a0c0f at bottom-right)
                            val ovRect = if (viewportSize.width > 0 && viewportSize.height > 0) {
                                ScreenCoordMapper.overviewViewportRect(
                                    viewportSize.width.toFloat(),
                                    viewportSize.height.toFloat(),
                                    imgW,
                                    imgH,
                                    zoom,
                                    panX,
                                    panY,
                                )
                            } else {
                                ScreenCoordMapper.NormalizedRect(0.104f, 0.166f, 0.312f, 0.633f)
                            }
                            Box(
                                modifier = Modifier
                                    .align(Alignment.BottomEnd)
                                    .padding(end = 12.dp, bottom = 12.dp)
                                    .size(width = 96.dp, height = 60.dp)
                                    .clip(RoundedCornerShape(6.dp))
                                    .background(Color(0xFF0A0C0F)),
                            ) {
                                if (bmp != null) {
                                    Image(
                                        bitmap = bmp.asImageBitmap(),
                                        contentDescription = null,
                                        contentScale = ContentScale.Crop,
                                        modifier = Modifier.fillMaxSize(),
                                    )
                                } else if (previewOverviewContent != null) {
                                    previewOverviewContent()
                                }
                                val highlightColour = colours.accentBase.copy(alpha = 0.50f)
                                Canvas(modifier = Modifier.fillMaxSize()) {
                                    drawRoundRect(
                                        color = highlightColour,
                                        topLeft = Offset(ovRect.left * size.width, ovRect.top * size.height),
                                        size = Size(ovRect.width * size.width, ovRect.height * size.height),
                                        cornerRadius = CornerRadius(2.dp.toPx(), 2.dp.toPx()),
                                    )
                                }
                            }
                        }
                    } else {
                        // X11.1 & X11.3: Fit-all centered 358x224 frame + status/age hint below
                        Column(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalAlignment = Alignment.CenterHorizontally,
                        ) {
                            Box(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .aspectRatio(16f / 10f)
                                    .clip(RoundedCornerShape(10.dp))
                                    .background(colours.surfaceRaised)
                                    .onSizeChanged { viewportSize = it }
                                    .pointerInput(imgW, imgH) {
                                        detectTransformGestures { _, _, gestureZoom, _ ->
                                            if (gestureZoom > 1.05f) {
                                                zoom = (zoom * gestureZoom).coerceIn(1f, 4f)
                                                activeTool = ViewTool.ZOOM
                                            }
                                        }
                                    }
                                    .pointerInput(state.frameId, viewportSize) {
                                        detectTapGestures(
                                            onTap = { pos ->
                                                ScreenCoordMapper.mapViewportTapToImageFraction(
                                                    pos.x,
                                                    pos.y,
                                                    viewportSize.width.toFloat(),
                                                    viewportSize.height.toFloat(),
                                                    imgW,
                                                    imgH,
                                                    1f,
                                                    0f,
                                                    0f,
                                                )?.let { (fx, fy) -> onPress("left", fx, fy) }
                                            },
                                            onLongPress = { pos ->
                                                ScreenCoordMapper.mapViewportTapToImageFraction(
                                                    pos.x,
                                                    pos.y,
                                                    viewportSize.width.toFloat(),
                                                    viewportSize.height.toFloat(),
                                                    imgW,
                                                    imgH,
                                                    1f,
                                                    0f,
                                                    0f,
                                                )?.let { (fx, fy) -> onPress("right", fx, fy) }
                                            },
                                        )
                                    },
                                contentAlignment = Alignment.Center,
                            ) {
                                val bmp = state.frameBitmap
                                if (bmp != null) {
                                    Image(
                                        bitmap = bmp.asImageBitmap(),
                                        contentDescription = stringResource(R.string.view_title),
                                        contentScale = ContentScale.Fit,
                                        modifier = Modifier.fillMaxSize(),
                                    )
                                } else if (previewCanvasContent != null) {
                                    previewCanvasContent(1f, 0f, 0f)
                                }
                            }

                            Spacer(Modifier.height(14.dp))

                            val showSlowAge = isSlow || state.frameAgeSeconds >= 2
                            val captionText = if (showSlowAge) {
                                val age = state.frameAgeSeconds.coerceAtLeast(if (isSlow) state.intervalSeconds else 2)
                                if (age == 1) {
                                    stringResource(R.string.view_age_one)
                                } else {
                                    LocaleDigits.localize(stringResource(R.string.view_age_many, age), bn)
                                }
                            } else {
                                stringResource(R.string.view_hint_wifi)
                            }
                            BasicText(
                                text = captionText,
                                style = TigerTheme.type.rowSub.copy(
                                    color = if (showSlowAge) colours.stateWarn else colours.textSecondary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                        }
                    }
                }
            }
        }

        // X11 bottom bar: 0,760 390x84 surface.sidebar with 5 actions
        DeskViewBottomBar(
            pointSelected = activeTool == ViewTool.POINT && !isZoomed,
            zoomSelected = activeTool == ViewTool.ZOOM || isZoomed,
            onPoint = { activeTool = ViewTool.POINT },
            onType = onOpenType,
            onZoom = {
                if (zoom < 1.9f) {
                    zoom = 2f
                    activeTool = ViewTool.ZOOM
                } else {
                    zoom = 1f
                    panX = 0f
                    panY = 0f
                    activeTool = ViewTool.POINT
                }
            },
            onFitAll = {
                zoom = 1f
                panX = 0f
                panY = 0f
                activeTool = ViewTool.POINT
            },
            onDone = onDone,
        )
    }
}

@Composable
private fun DeskViewBottomBar(
    pointSelected: Boolean,
    zoomSelected: Boolean,
    onPoint: () -> Unit,
    onType: () -> Unit,
    onZoom: () -> Unit,
    onFitAll: () -> Unit,
    onDone: () -> Unit,
) {
    val colours = TigerTheme.colours
    val density = LocalDensity.current
    val navBottom = with(density) { WindowInsets.navigationBars.getBottom(density).toDp() }
    val barHeight = maxOf(84.dp, 60.dp + navBottom)
    val contentBottomPad = (barHeight - 56.dp).coerceAtLeast(10.dp)

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .background(colours.surfaceSidebar)
            .height(barHeight)
            .padding(start = 8.dp, end = 8.dp, top = 16.dp, bottom = contentBottomPad),
        horizontalArrangement = Arrangement.SpaceEvenly,
        verticalAlignment = Alignment.Top,
    ) {
        ViewBarItem(R.drawable.ic_cursor, R.string.view_bar_point, pointSelected, onPoint, Modifier.weight(1f))
        ViewBarItem(R.drawable.ic_keyboard, R.string.view_bar_type, false, onType, Modifier.weight(1f))
        ViewBarItem(R.drawable.ic_magnifying_glass, R.string.view_bar_zoom, zoomSelected, onZoom, Modifier.weight(1f))
        ViewBarItem(R.drawable.ic_monitor, R.string.view_bar_fit_all, false, onFitAll, Modifier.weight(1f))
        ViewBarItem(R.drawable.ic_x, R.string.view_bar_done, false, onDone, Modifier.weight(1f))
    }
}

@Composable
private fun ViewBarItem(
    @DrawableRes iconRes: Int,
    @StringRes labelRes: Int,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val colours = TigerTheme.colours
    val fg = if (selected) colours.accentBase else colours.textSecondary
    Column(
        modifier = modifier
            .defaultMinSize(minHeight = 40.dp)
            .clickable(
                role = Role.Button,
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onClick = onClick,
            ),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        TigerIcon(
            resId = iconRes,
            contentDescription = null,
            size = 20.dp,
            tint = fg,
        )
        BasicText(
            text = stringResource(labelRes),
            style = TigerTheme.type.caption.copy(color = fg),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

private tailrec fun Context.findActivity(): Activity? = when (this) {
    is Activity -> this
    is ContextWrapper -> baseContext.findActivity()
    else -> null
}
