clear; clc; close all;

%% =========================================================
%% plotLeveledKnifeProfile.m
%%
%% יוצר שני גרפים מקובץ פרופיל MAT:
%% 1. פרופיל סופי לאחר baseline leveling
%% 2. הפרופיל המקורי עם קו הרקע ששימש ל-leveling
%% אפשר לקבוע גם תחילת תחום ניתוח וגם סוף תחום ניתוח.
%%
%% אפשר להזין ידנית מיקומי פיקים במ"מ, והתוכנית תוסיף
%% חצים אנכיים עם ציון המרחק מהקצה.
%% =========================================================

%% ===================== הגדרות משתמש ======================

matFile = "";  % אם ריק, ייפתח חלון לבחירת MAT

cutoff_mm = 5.0;

% סוף תחום הניתוח במ"מ. אם אין צורך בגבול ימני, השאר Inf.
% לדוגמה, כדי להציג ולנתח רק עד 40 מ"מ:
end_mm = 53.0;
%end_mm = Inf;
baselineWindow_mm = 5.0;
lowPercentile = 5;
baselineSmoothSigma_mm = 1.0;

% דוגמה:
% Knife1 1970
%  peakPo sitions_mm = [7 9  10 10.7 11.6 12 13 16 17.5 22 25 26 29 32 37];
% Knife2 1975
    peakPositions_mm = [ 9.63 18.4 23 23.55 29 33 36 38.7 39.2 43 50]
%Knife4 1979
% peakPositions_mm =[7.7 11 13 15 18 22.3 24 26.9 29.6  30.1 32 35 37 45 50 ];
% Knife3
%peakPositions_mm =[7 9 11.5 12.7 15 17 21 23.6 28.7 30 36.6 ];

markPeaksOnOriginal = true;markPeaksOnFinal = true;

% אם true, גרף המקור יציג גם את אזור 0-cutoff_mm.
% קו הרקע יוצג רק מן cutoff והלאה.
showExcludedRegionInOriginal = false;


%% ===================== טעינת הקובץ ========================

if strlength(matFile) == 0
    [fileName, folderName] = uigetfile("*.mat", "בחר קובץ פרופיל MAT");
    if isequal(fileName, 0)
        error("לא נבחר קובץ.");
    end
    matFile = fullfile(folderName, fileName);
else
    [folderName, nameOnly, extOnly] = fileparts(matFile);
    if strlength(folderName) == 0
        folderName = pwd;
        matFile = fullfile(folderName, nameOnly + extOnly);
    end
    fileName = nameOnly + extOnly;
end

S = load(matFile);

if ~isfield(S, "x_mm")
    error("בקובץ לא נמצא המשתנה x_mm.");
end

if ~isfield(S, "profile_smooth")
    error("בקובץ לא נמצא המשתנה profile_smooth.");
end

xAll = double(S.x_mm(:)');
pAll = double(S.profile_smooth(:)');

if numel(xAll) ~= numel(pAll)
    error("x_mm ו-profile_smooth אינם באותו אורך.");
end

[~, baseName, ~] = fileparts(fileName);

%% ===================== חיתוך אזור הקצה ====================

valid = xAll >= cutoff_mm & xAll <= end_mm;

x = xAll(valid);
p = pAll(valid);

if numel(x) < 20
    error("נשארו מעט מדי נקודות בתחום הניתוח שנבחר.");
end

dx = median(diff(x));

fprintf("\n--- Baseline leveling ---\n");
fprintf("File: %s\n", fileName);
fprintf("Sample spacing = %.6f mm\n", dx);
fprintf("Start = %.3f mm\n", cutoff_mm);
if isfinite(end_mm)
    fprintf("End = %.3f mm\n", end_mm);
else
    fprintf("End = end of profile\n");
end

%% ===================== קו הרקע ============================

baselineWindowN = round(baselineWindow_mm / dx);

if baselineWindowN < 3
    baselineWindowN = 3;
end

if mod(baselineWindowN, 2) == 0
    baselineWindowN = baselineWindowN + 1;
end

fprintf("Low-point window = %d samples = %.3f mm\n", ...
    baselineWindowN, baselineWindowN * dx);

% 1. קו ראשוני המבוסס על האחוזון הנמוך המקומי
lowLine = movingPercentile(p, baselineWindowN, lowPercentile);

% 2. החלקת קו הרקע בעזרת Gaussian
sigmaSamples = baselineSmoothSigma_mm / dx;
baseline = gaussianSmoothWithEndpointPadding(lowLine, sigmaSamples);

% 3. חיסור קו הרקע
profileLeveledSigned = p - baseline;

% 4. הפלט המוצג הוא עודף ההחזר מעל הרקע המקומי
profileLeveled = max(profileLeveledSigned, 0);

fprintf("Baseline smoothing sigma = %.2f samples = %.3f mm\n", ...
    sigmaSamples, baselineSmoothSigma_mm);

fprintf("Negative points before clipping = %.2f %%\n", ...
    100 * mean(profileLeveledSigned < 0));

%% ===================== בדיקת מיקומי הפיקים =================

peakPositions_mm = double(peakPositions_mm(:)');

if ~isempty(peakPositions_mm)
    outside = peakPositions_mm < min(x) | peakPositions_mm > max(x);

    if any(outside)
        warning("חלק ממיקומי הפיקים נמצאים מחוץ לתחום המוצג ולא יסומנו.");
    end

    peakPositions_mm = peakPositions_mm(~outside);
end

%% =========================================================
%% גרף 1: התוצאה הסופית
%% =========================================================

figFinal = figure("Name", "Final leveled profile", "Color", "w");

plot(x, profileLeveled, "k-", "LineWidth", 1.4);
hold on;

yline(0, "k--", "LineWidth", 0.8);

xlabel("Distance from blade edge (mm)");
ylabel("Excess reflected intensity above local baseline");

title({"Baseline-leveled intensity profile"; baseName}, ...
    "Interpreter", "none");

grid on;
box on;
xlim([min(x) max(x)]);

if markPeaksOnFinal && ~isempty(peakPositions_mm)
    addPeakArrows(x, profileLeveled, peakPositions_mm);
end

%% =========================================================
%% גרף 2: הפרופיל המקורי + קו הרקע
%% =========================================================

figOriginal = figure("Name", "Original profile with baseline", "Color", "w");

hold on;

if showExcludedRegionInOriginal
    plot(xAll, pAll, "k-", "LineWidth", 1.2);

    xline(cutoff_mm, "k:", "LineWidth", 1.0, ...
        "Label", sprintf("start %.1f mm", cutoff_mm));

    if isfinite(end_mm)
        xline(end_mm, "k:", "LineWidth", 1.0, ...
            "Label", sprintf("end %.1f mm", end_mm));
    end
else
    plot(x, p, "k-", "LineWidth", 1.2);
end

plot(x, baseline, "k--", "LineWidth", 2.0);

xlabel("Distance from blade edge (mm)");
ylabel("GREEN intensity");

title({"Original intensity profile and estimated local baseline"; baseName}, ...
    "Interpreter", "none");

legend("Original smoothed profile", ...
       "Estimated local baseline", ...
       "Location", "best");

grid on;
box on;

if showExcludedRegionInOriginal
    xlim([min(xAll) max(xAll)]);
else
    xlim([min(x) max(x)]);
end

if markPeaksOnOriginal && ~isempty(peakPositions_mm)
    addPeakArrows(x, p, peakPositions_mm);
end

%% =========================================================
%% שמירת קבצים: PNG + FIG בלבד
%% =========================================================

outFinalPNG = fullfile( ...
    folderName, ...
    baseName + "_leveled_final.png");

outBaselinePNG = fullfile( ...
    folderName, ...
    baseName + "_original_with_baseline.png");

outFinalFIG = fullfile( ...
    folderName, ...
    baseName + "_leveled_final.fig");

outBaselineFIG = fullfile( ...
    folderName, ...
    baseName + "_original_with_baseline.fig");

% PNG באיכות גבוהה להדפסה/הכנסה לעבודה
exportgraphics( ...
    figFinal, ...
    outFinalPNG, ...
    "Resolution", 300);

exportgraphics( ...
    figOriginal, ...
    outBaselinePNG, ...
    "Resolution", 300);

% FIG לשינוי עתידי בתוך MATLAB
savefig(figFinal, outFinalFIG);
savefig(figOriginal, outBaselineFIG);

fprintf("\nSaved:\n");
fprintf("%s\n", outFinalPNG);
fprintf("%s\n", outFinalFIG);
fprintf("%s\n", outBaselinePNG);
fprintf("%s\n", outBaselineFIG);


%% =========================================================
%% פונקציה: אחוזון נע
%% אינה דורשת Statistics Toolbox
%% =========================================================

function q = movingPercentile(y, winN, percentileValue)

    y = double(y(:)');
    n = numel(y);
    q = nan(size(y));

    halfWin = floor(winN / 2);

    for i = 1:n
        i1 = max(1, i-halfWin);
        i2 = min(n, i+halfWin);

        localValues = y(i1:i2);

        q(i) = percentileNoToolbox(localValues, percentileValue);
    end
end

%% =========================================================
%% פונקציה: חישוב אחוזון ללא Toolbox
%% =========================================================

function q = percentileNoToolbox(v, percentileValue)

    v = double(v(:));
    v = v(isfinite(v));

    if isempty(v)
        q = NaN;
        return;
    end

    v = sort(v);

    if numel(v) == 1
        q = v(1);
        return;
    end

    p = min(100, max(0, percentileValue));

    pos = 1 + (numel(v)-1) * p/100;

    lo = floor(pos);
    hi = ceil(pos);

    if lo == hi
        q = v(lo);
    else
        fraction = pos - lo;
        q = v(lo) * (1-fraction) + v(hi) * fraction;
    end
end

%% =========================================================
%% פונקציה: Gaussian smoothing עם padding בקצוות
%% sigmaSamples הוא sigma ביחידות של דגימות
%% =========================================================

function ySmooth = gaussianSmoothWithEndpointPadding(y, sigmaSamples)

    y = double(y(:)');

    if sigmaSamples <= 0
        ySmooth = y;
        return;
    end

    halfWidth = max(1, ceil(4*sigmaSamples));

    k = -halfWidth:halfWidth;

    g = exp(-0.5 * (k / sigmaSamples).^2);
    g = g / sum(g);

    yPad = [ ...
        repmat(y(1), 1, halfWidth), ...
        y, ...
        repmat(y(end), 1, halfWidth)];

    z = conv(yPad, g, "same");

    ySmooth = z(halfWidth+1 : halfWidth+numel(y));
end

%% =========================================================
%% פונקציה: הוספת חצים קצרים בשלוש קומות
%%
%% עקרונות התצוגה:
%% - כל ראשי החצים מסתיימים באותו גובה, מעט מעל הפיק הגבוה ביותר.
%% - הכיתובים מסודרים בשלוש קומות קרובות יחסית.
%% - החץ נמצא מתחת לקצה השמאלי של הכיתוב, כדי שלא יחצה כיתוב
%%   שנמצא בקומה שמתחתיו.
%% =========================================================

function addPeakArrows(x, y, peakPositions_mm)

    x = double(x(:)');
    y = double(y(:)');

    ax = gca;
    fig = ancestor(ax, "figure");

    % טווח הנתונים האמיתי
    yDataMin = min(y);
    yDataMax = max(y);
    yDataRange = yDataMax - yDataMin;

    if yDataRange <= 0
        yDataRange = 1;
    end

    % כל ראשי החצים יסתיימו כאן:
    % מעט מעל הפיק הגבוה ביותר
    tipGapFrac = 0.055;
    yTip = yDataMax + tipGapFrac * yDataRange;

    % שלוש קומות של תחילת החץ/הכיתוב.
    % ההפרש בין הקומות קטן יחסית.
    %
    % הסדר כאן הוא: קומה עליונה, אמצעית, תחתונה.
    arrowLengthFrac = [0.28, 0.235, 0.19];

    yStartRows = yTip + arrowLengthFrac * yDataRange;

    % מעט מקום מעל הקומה העליונה עבור הטקסט
    textTopMarginFrac = 0.08;
    desiredTop = max(yStartRows) + textTopMarginFrac * yDataRange;

    % שמירת הגבול התחתון הקיים והרחבת הגבול העליון לפי הצורך
    yl0 = ax.YLim;
    ylim([yl0(1), max(yl0(2), desiredTop)]);

    drawnow;

    yl = ax.YLim;
    xl = ax.XLim;

    % הכיתוב כמעט צמוד לתחילת החץ
    textGap = 0.012 * yDataRange;

    % שומרים יחידות וממירים זמנית ל-normalized
    oldAxUnits = ax.Units;
    ax.Units = "normalized";
    axPos = ax.Position;

    for k = 1:numel(peakPositions_mm)

        xp = peakPositions_mm(k);

        [~, idx] = min(abs(x - xp));
        xPeak = x(idx);

        % שלוש קומות לסירוגין
        row = mod(k-1, 3) + 1;

        yStart = yStartRows(row);

        % המרה לקואורדינטות normalized של ה-figure
        xNorm = axPos(1) + ...
            (xPeak - xl(1)) / (xl(2)-xl(1)) * axPos(3);

        yStartNorm = axPos(2) + ...
            (yStart - yl(1)) / (yl(2)-yl(1)) * axPos(4);

        yTipNorm = axPos(2) + ...
            (yTip - yl(1)) / (yl(2)-yl(1)) * axPos(4);

        % חץ אנכי; כל החצים מסתיימים באותו yTip
        annotation( ...
            fig, ...
            "arrow", ...
            [xNorm xNorm], ...
            [yStartNorm yTipNorm], ...
            "Color", "k", ...
            "LineWidth", 1.0, ...
            "HeadLength", 6, ...
            "HeadWidth", 4);

        % הכיתוב מתחיל בדיוק מעל ציר החץ:
        % כלומר החץ נמצא מתחת לקצה השמאלי של הכיתוב
        text( ...
            ax, ...
            xPeak, ...
            yStart + textGap, ...
            sprintf("%.1f mm", xp), ...
            "HorizontalAlignment", "left", ...
            "VerticalAlignment", "bottom", ...
            "FontSize", 7, ...
            "FontWeight", "normal", ...
            "Color", "k", ...
            "BackgroundColor", "white", ...
            "Margin", 0.25, ...
            "Clipping", "off", ...
            "HandleVisibility", "off");
    end

    ax.Units = oldAxUnits;
end
