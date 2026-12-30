package dev.nyurasova.milon.ui.theme

import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

// ---------------------------------------------------------------------------
// 1. Цвета, которых нет в Material 3
//
// У Material 3 есть роли primary, surface, error и т.д., но нет ролей
// «верный ответ», «неверный ответ», «ударение». Их храним в своём классе.
// @Immutable обещает Compose, что объект не меняется после создания:
// так Compose не перерисовывает экраны зря.
// ---------------------------------------------------------------------------
@Immutable
data class AppColors(
    val answerCorrect: Color,       // фон варианта «верно»
    val onAnswerCorrect: Color,     // текст и иконка на нём
    val answerWrong: Color,         // фон варианта «ошибка»
    val onAnswerWrong: Color,
    val answerWrongBorder: Color,   // рамка варианта «ошибка»: светлая плашка
                                    // почти сливается со светлой карточкой
    val answerNeutralBorder: Color, // рамка остальных вариантов
    val progress: Color,            // полоска прогресса сессии
    val progressTrack: Color,       // «пустая» часть полоски
    val stress: Color,              // ударная буква и слог (см. ARCHITECTURE «Ударение»)
    val wordHighlight: Color,       // фон выделенного слова в читалке
    val onWordHighlight: Color,
)

// ---------------------------------------------------------------------------
// 2. Список встроенных тем
//
// Новая тема = новое значение в enum + новая ветка в themeColors().
// Экраны при этом не меняются. Названия тем для экрана настроек —
// в strings.xml (theme_moss_sky, theme_olive_violet, theme_mist_olive,
// theme_plum_lime), а не здесь.
// ---------------------------------------------------------------------------
enum class AppThemeId { MossSky, OliveViolet, MistOlive, PlumLime }

private class ThemeColors(val scheme: ColorScheme, val app: AppColors)

// Как читать схемы ниже.
// lightColorScheme(...) принимает именованные параметры. Роль, которую мы
// не указали, получает стандартный цвет Material 3, поэтому заданы все роли,
// которые встречаются в обычных компонентах.
// Пара «X / onX»: X — фон, onX — текст и иконки поверх него.
// Число в комментарии — контраст пары по WCAG: для текста нужно ≥ 4.5:1,
// для рамок и полосок ≥ 3:1.

// ---------------------------------------------------------------------------
// 3. «Мох и небо» (по умолчанию)
// ---------------------------------------------------------------------------
private val MossSkyScheme = lightColorScheme(
    primary = StormyTeal, onPrimary = Cream,                    // 5.7
    primaryContainer = TealTint, onPrimaryContainer = Ink,      // 10.2
    inversePrimary = SkyAqua,                                   // кнопка в Snackbar
    secondary = ForestMoss, onSecondary = Color.White,          // 5.1
    secondaryContainer = MossTint, onSecondaryContainer = Ink,  // 10.5
    tertiary = Gold, onTertiary = Ink,                          // 10.4
    tertiaryContainer = GoldTint, onTertiaryContainer = Ink,    // 12.3
    background = ForestMoss, onBackground = Color.White,        // 5.1
    surface = Cream, onSurface = Ink,                           // 14.0
    surfaceVariant = Cream8, onSurfaceVariant = InkMuted,       // 6.6
    surfaceTint = Cream,          // = surface: приподнятые элементы не окрашиваются
    surfaceBright = Cream,
    surfaceDim = Cream10,
    surfaceContainerLowest = Color.White,
    surfaceContainerLow = Cream,
    surfaceContainer = Cream3,
    surfaceContainerHigh = Cream5,
    surfaceContainerHighest = Cream7,
    inverseSurface = Ink, inverseOnSurface = Cream,             // 14.0
    error = Rust, onError = Cream,                              // 6.4
    errorContainer = RustTint, onErrorContainer = Ink,          // 10.7
    outline = Outline,                                          // 3.5
    outlineVariant = OutlineSoft,                               // только декоративные разделители
    scrim = Color.Black,
)

private val MossSkyAppColors = AppColors(
    answerCorrect = StormyTeal, onAnswerCorrect = Cream,        // 5.7
    answerWrong = SkyAqua, onAnswerWrong = Ink,                 // 8.4
    answerWrongBorder = Ink,
    answerNeutralBorder = Outline,
    progress = Gold,
    progressTrack = Color.White.copy(alpha = 0.3f),             // полоска лежит на мхе
    stress = StormyTeal,                                        // 5.7 на Cream
    wordHighlight = Gold, onWordHighlight = Ink,                // 10.4
)

// ---------------------------------------------------------------------------
// 4. «Олива и фиолет»
// ---------------------------------------------------------------------------
private val OliveVioletScheme = lightColorScheme(
    primary = Violet, onPrimary = Color.White,                          // 14.1
    primaryContainer = OvPrimaryContainer, onPrimaryContainer = Violet, // 8.9
    inversePrimary = OliveLight,                                        // 7.7 на Violet
    secondary = Sage, onSecondary = Night,                              // 5.9
    secondaryContainer = OvSecondaryContainer, onSecondaryContainer = Violet, // 9.9
    tertiary = OliveLight, onTertiary = Violet,                         // 7.7
    tertiaryContainer = OvTertiaryContainer, onTertiaryContainer = Violet,    // 9.9
    background = Olive, onBackground = Color.White,                     // 5.5
    surface = OvSurface, onSurface = Violet,                            // 12.6
    surfaceVariant = OvSurface8, onSurfaceVariant = OvInkMuted,         // 6.2
    surfaceTint = OvSurface,
    surfaceBright = OvSurface,
    surfaceDim = OvSurface10,
    surfaceContainerLowest = Color.White,
    surfaceContainerLow = OvSurface,
    surfaceContainer = OvSurface3,
    surfaceContainerHigh = OvSurface5,
    surfaceContainerHighest = OvSurface7,
    inverseSurface = Violet, inverseOnSurface = OvSurface,              // 12.6
    error = Rust, onError = Color.White,                                // 6.8
    errorContainer = OvErrorContainer, onErrorContainer = Violet,       // 9.6
    outline = OvOutline,                                                // 3.4
    outlineVariant = OvOutlineSoft,
    scrim = Color.Black,
)

private val OliveVioletAppColors = AppColors(
    answerCorrect = Violet, onAnswerCorrect = Color.White,      // 14.1
    answerWrong = OliveLight, onAnswerWrong = Violet,           // 7.7
    answerWrongBorder = Violet,
    answerNeutralBorder = OvOutline,
    progress = Lime,                                            // 3.8 на Olive
    progressTrack = Color.White.copy(alpha = 0.3f),
    stress = Ochre,                                             // 4.9 на OvSurface
    wordHighlight = OliveLight, onWordHighlight = Violet,       // 7.7
)

// ---------------------------------------------------------------------------
// 5. «Туман и олива»
// ---------------------------------------------------------------------------
private val MistOliveScheme = lightColorScheme(
    primary = Violet, onPrimary = Color.White,                          // 14.1
    primaryContainer = MoPrimaryContainer, onPrimaryContainer = MistInk,     // 8.2
    inversePrimary = OliveLight,                                        // 6.7 на MistInk
    secondary = Mauve, onSecondary = Night,                             // 6.8
    secondaryContainer = MoSecondaryContainer, onSecondaryContainer = MistInk, // 9.4
    tertiary = OliveLight, onTertiary = Violet,                         // 7.7
    tertiaryContainer = MoTertiaryContainer, onTertiaryContainer = MistInk,    // 8.8
    background = Mist, onBackground = MistWhite,                        // 6.6
    surface = MistWhite, onSurface = MistInk,                           // 11.6
    surfaceVariant = MoSurface8, onSurfaceVariant = MoInkMuted,         // 5.5
    surfaceTint = MistWhite,
    surfaceBright = MistWhite,
    surfaceDim = MoSurface10,
    surfaceContainerLowest = Color.White,
    surfaceContainerLow = MistWhite,
    surfaceContainer = MoSurface3,
    surfaceContainerHigh = MoSurface5,
    surfaceContainerHighest = MoSurface7,
    inverseSurface = MistInk, inverseOnSurface = MistWhite,             // 11.6
    error = Rust, onError = Color.White,                                // 6.8
    errorContainer = MoErrorContainer, onErrorContainer = MistInk,      // 8.8
    outline = MoOutline,                                                // 3.1
    outlineVariant = MoOutlineSoft,
    scrim = Color.Black,
)

private val MistOliveAppColors = AppColors(
    answerCorrect = Violet, onAnswerCorrect = Color.White,      // 14.1
    answerWrong = OliveLight, onAnswerWrong = Violet,           // 7.7
    answerWrongBorder = Violet,
    answerNeutralBorder = MoOutline,
    progress = OliveLight,                                      // 3.8 на Mist
    progressTrack = MistWhite.copy(alpha = 0.3f),
    stress = Ochre,                                             // 5.2 на MistWhite
    wordHighlight = OliveLight, onWordHighlight = Violet,       // 7.7
)

// ---------------------------------------------------------------------------
// 6. «Слива и лайм»
// ---------------------------------------------------------------------------
private val PlumLimeScheme = lightColorScheme(
    primary = Plum, onPrimary = Color.White,                            // 8.1
    primaryContainer = PlPrimaryContainer, onPrimaryContainer = PlumInk,     // 9.6
    inversePrimary = Lime,                                              // 9.4 на PlumInk
    secondary = Lagoon, onSecondary = NearBlack,                        // 5.7
    secondaryContainer = PlSecondaryContainer, onSecondaryContainer = PlumInk, // 9.8
    tertiary = Lime, onTertiary = PlumInk,                              // 9.4
    tertiaryContainer = PlTertiaryContainer, onTertiaryContainer = PlumInk,    // 10.9
    background = Plum, onBackground = Color.White,                      // 8.1
    surface = PlSurface, onSurface = PlumInk,                           // 12.7
    surfaceVariant = PlSurface8, onSurfaceVariant = PlInkMuted,         // 5.9
    surfaceTint = PlSurface,
    surfaceBright = PlSurface,
    surfaceDim = PlSurface10,
    surfaceContainerLowest = Color.White,
    surfaceContainerLow = PlSurface,
    surfaceContainer = PlSurface3,
    surfaceContainerHigh = PlSurface5,
    surfaceContainerHighest = PlSurface7,
    inverseSurface = PlumInk, inverseOnSurface = PlSurface,             // 12.7
    error = Rust, onError = Color.White,                                // 6.8
    errorContainer = PlErrorContainer, onErrorContainer = PlumInk,      // 9.6
    outline = PlOutline,                                                // 3.3
    outlineVariant = PlOutlineSoft,
    scrim = Color.Black,
)

private val PlumLimeAppColors = AppColors(
    answerCorrect = Plum, onAnswerCorrect = Color.White,        // 8.1
    answerWrong = Lime, onAnswerWrong = PlumInk,                // 9.4
    answerWrongBorder = PlumInk,
    answerNeutralBorder = PlOutline,
    progress = Orange,                                          // 3.8 на Plum
    progressTrack = Color.White.copy(alpha = 0.3f),
    stress = Ochre,                                             // 5.1 на PlSurface
    wordHighlight = Lime, onWordHighlight = PlumInk,            // 9.4
)

private fun themeColors(id: AppThemeId): ThemeColors = when (id) {
    AppThemeId.MossSky -> ThemeColors(MossSkyScheme, MossSkyAppColors)
    AppThemeId.OliveViolet -> ThemeColors(OliveVioletScheme, OliveVioletAppColors)
    AppThemeId.MistOlive -> ThemeColors(MistOliveScheme, MistOliveAppColors)
    AppThemeId.PlumLime -> ThemeColors(PlumLimeScheme, PlumLimeAppColors)
}

// ---------------------------------------------------------------------------
// 7. Как AppColors попадают в экраны
//
// CompositionLocal — значение, которое задаётся один раз наверху дерева
// экранов и доступно любому composable ниже, без передачи через параметры.
// MaterialTheme передаёт свои цвета точно так же.
// ---------------------------------------------------------------------------
private val LocalAppColors = staticCompositionLocalOf<AppColors> {
    error("AppColors не заданы: оберни экран в MilonTheme { ... }")
}

/**
 * Тема приложения. В MainActivity:
 *
 *     setContent {
 *         MilonTheme(themeId = выбранная_тема_из_настроек) { AppNavHost() }
 *     }
 *
 * Цвета обоев телефона (Dynamic Color, Android 12+) не используются намеренно:
 * темы подобраны вручную, в том числе под аномальную трихромазию.
 * Тёмных версий пока нет: темы всегда светлые.
 */
@Composable
fun MilonTheme(
    themeId: AppThemeId = AppThemeId.MossSky,
    content: @Composable () -> Unit,
) {
    val colors = themeColors(themeId)
    CompositionLocalProvider(LocalAppColors provides colors.app) {
        MaterialTheme(colorScheme = colors.scheme, content = content)
    }
}

/**
 * Доступ к своим цветам из любого экрана, по аналогии с MaterialTheme.colorScheme:
 *
 *     val c = AppTheme.colors
 *     Surface(
 *         color = c.answerWrong,
 *         contentColor = c.onAnswerWrong,
 *         border = BorderStroke(1.5.dp, c.answerWrongBorder),
 *     ) {
 *         Row {
 *             Icon(painterResource(R.drawable.ic_cross), contentDescription = stringResource(R.string.answer_wrong))
 *             Text(option.text)
 *         }
 *     }
 *
 * Правило: «верно» и «ошибка» всегда показываются цветом И иконкой (✓ / ✗).
 */
object AppTheme {
    val colors: AppColors
        @Composable
        @ReadOnlyComposable
        get() = LocalAppColors.current
}
