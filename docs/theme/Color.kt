package dev.nyurasova.milon.ui.theme

import androidx.compose.ui.graphics.Color

// ---------------------------------------------------------------------------
// Здесь только сами цвета. Какой цвет за что отвечает (кнопки, фон, «верно»…),
// задаётся в Theme.kt.
//
// Color(0xFFRRGGBB): первые два знака после 0x — прозрачность (FF = непрозрачный),
// дальше обычный hex цвета. Color(0xFF577901) = #577901 без прозрачности.
//
// Оттенки с пометкой «A + n% B» получены смешиванием двух цветов.
// ---------------------------------------------------------------------------

// ===== Общие для всех тем =====
val Rust = Color(0xFF9C3D00)          // системные ошибки (нет сети, неверный ввод)
val Ochre = Color(0xFF925F06)         // ударение в темах Олива/Туман/Слива: #F49F0A + 40% чёрного

// ===== «Мох и небо» =====
val ForestMoss = Color(0xFF577901)    // фон экранов
val SkyAqua = Color(0xFF1FD2FF)       // «ошибка» в тренировке
val StormyTeal = Color(0xFF0D6D6B)    // «верно», кнопки и переключатели, ударение
val Gold = Color(0xFFFFD20A)          // прогресс, выделенное слово в читалке
val MintGlow = Color(0xFF8EFB88)      // пока не используется; только для украшений,
                                      // никогда рядом с Gold в роли «верно / ошибка»
val Cream = Color(0xFFFAF7EC)         // карточки, читалка, списки
val Ink = Color(0xFF0B2B2A)           // основной текст

val TealTint = Color(0xFFC6D9D0)      // Cream + 22% StormyTeal
val MossTint = Color(0xFFD6DBB8)      // Cream + 22% ForestMoss
val GoldTint = Color(0xFFFCE892)      // Cream + 40% Gold
val RustTint = Color(0xFFE9D6C2)      // Cream + 18% Rust
val Cream3 = Color(0xFFF3F1E6)        // Cream + 3% Ink
val Cream5 = Color(0xFFEEEDE2)        // Cream + 5% Ink
val Cream7 = Color(0xFFE9E9DE)        // Cream + 7% Ink
val Cream8 = Color(0xFFE7E7DC)        // Cream + 8% Ink
val Cream10 = Color(0xFFE2E3D9)       // Cream + 10% Ink
val InkMuted = Color(0xFF3B5451)      // второстепенный текст: Cream + 80% Ink
val Outline = Color(0xFF778781)       // рамки: Cream + 55% Ink
val OutlineSoft = Color(0xFFCFD2C9)   // разделители: Cream + 18% Ink

// ===== Цвета палитр «Олива и фиолет», «Туман и олива», «Слива и лайм» =====
val Olive = Color(0xFF626D58)
val OliveLight = Color(0xFFBDC667)
val Sage = Color(0xFF77966D)
val Violet = Color(0xFF44184F)
val Night = Color(0xFF1F0318)
val Lime = Color(0xFFCBDF90)
val Mist = Color(0xFF655560)
val MistWhite = Color(0xFFFCF7FF)
val MistInk = Color(0xFF3D3239)
val Mauve = Color(0xFFA4969B)
val Plum = Color(0xFF63475A)
val PlumInk = Color(0xFF3A2935)
val Orange = Color(0xFFF49F0A)
val Lagoon = Color(0xFF00A6A6)
val NearBlack = Color(0xFF1E1A1D)

// ----- «Олива и фиолет»: оттенки от карточки OvSurface и текста Violet -----
val OvSurface = Color(0xFFF2F4E1)               // OliveLight + 80% белого
val OvPrimaryContainer = Color(0xFFD3CCC7)      // OvSurface + 18% Violet
val OvSecondaryContainer = Color(0xFFD3DCC4)    // OvSurface + 25% Sage
val OvTertiaryContainer = Color(0xFFD8DDA4)     // OvSurface + 50% OliveLight
val OvErrorContainer = Color(0xFFE3D3B8)        // OvSurface + 18% Rust
val OvSurface3 = Color(0xFFEDEDDD)              // OvSurface + 3% Violet
val OvSurface5 = Color(0xFFE9E9DA)              // + 5%
val OvSurface7 = Color(0xFFE6E5D7)              // + 7%
val OvSurface8 = Color(0xFFE4E2D5)              // + 8%
val OvSurface10 = Color(0xFFE1DED2)             // + 10%
val OvInkMuted = Color(0xFF67446C)              // + 80%
val OvOutline = Color(0xFF927B91)               // + 55%
val OvOutlineSoft = Color(0xFFD3CCC7)           // + 18%

// ----- «Туман и олива»: оттенки от карточки MistWhite и текста MistInk -----
val MoPrimaryContainer = Color(0xFFDBCFDF)      // MistWhite + 18% Violet
val MoSecondaryContainer = Color(0xFFE6DFE6)    // MistWhite + 25% Mauve
val MoTertiaryContainer = Color(0xFFDCDEB3)     // MistWhite + 50% OliveLight
val MoErrorContainer = Color(0xFFEBD6D1)        // MistWhite + 18% Rust
val MoSurface3 = Color(0xFFF6F1F9)              // MistWhite + 3% MistInk
val MoSurface5 = Color(0xFFF2EDF5)              // + 5%
val MoSurface7 = Color(0xFFEFE9F1)              // + 7%
val MoSurface8 = Color(0xFFEDE7EF)              // + 8%
val MoSurface10 = Color(0xFFE9E3EB)             // + 10%
val MoInkMuted = Color(0xFF635961)              // + 80%
val MoOutline = Color(0xFF938B92)               // + 55%
val MoOutlineSoft = Color(0xFFDAD4DB)           // + 18%

// ----- «Слива и лайм»: оттенки от карточки PlSurface и текста PlumInk -----
val PlSurface = Color(0xFFF5F9E9)               // Lime + 80% белого
val PlPrimaryContainer = Color(0xFFDBD9CF)      // PlSurface + 18% Plum
val PlSecondaryContainer = Color(0xFFB8E4D8)    // PlSurface + 25% Lagoon
val PlTertiaryContainer = Color(0xFFE0ECBC)     // PlSurface + 50% Lime
val PlErrorContainer = Color(0xFFE5D7BF)        // PlSurface + 18% Rust
val PlSurface3 = Color(0xFFEFF3E4)              // PlSurface + 3% PlumInk
val PlSurface5 = Color(0xFFECEFE0)              // + 5%
val PlSurface7 = Color(0xFFE8EADC)              // + 7%
val PlSurface8 = Color(0xFFE6E8DB)              // + 8%
val PlSurface10 = Color(0xFFE2E4D7)             // + 10%
val PlInkMuted = Color(0xFF5F5359)              // + 80%
val PlOutline = Color(0xFF8E8786)               // + 55%
val PlOutlineSoft = Color(0xFFD3D4C9)           // + 18%
