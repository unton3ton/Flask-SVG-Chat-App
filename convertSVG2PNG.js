// node convert.js logo.svg logo.png

// npm install canvg canvas @xmldom/xmldom
const fs = require('fs');
const canvasModule = require('canvas');
const { createCanvas } = canvasModule;
const { Canvg, presets } = require('canvg');
const { DOMParser } = require('@xmldom/xmldom');

// Пресет для Node.js: canvg требует DOMParser и canvas
const preset = presets.node({ DOMParser, canvas: canvasModule });

async function convertSvgToPng(inputPath, outputPath) {
  const svgData = fs.readFileSync(inputPath, 'utf8');

  // Извлекаем размеры из корневого <svg> (упрощённо)
  const widthMatch = svgData.match(/<svg[^>]*width="([^"]+)"/);
  const heightMatch = svgData.match(/<svg[^>]*height="([^"]+)"/);
  const width = widthMatch ? parseFloat(widthMatch[1]) : 800;
  const height = heightMatch ? parseFloat(heightMatch[1]) : 600;

  const canvas = createCanvas(width, height);
  const ctx = canvas.getContext('2d');

  // Передаём preset третьим аргументом — обязательно для Node.js
  const v = Canvg.fromString(ctx, svgData, preset);
  await v.render();

  const buffer = canvas.toBuffer('image/png');
  fs.writeFileSync(outputPath, buffer);
  console.log(`Файл сохранен: ${outputPath}`);
}

// convertSvgToPng('./input.svg', './output.png')
//   .catch(err => console.error('Ошибка конвертации:', err));

const [inputPath, outputPath] = process.argv.slice(2);

if (!inputPath) {
  console.error('Ошибка: укажите путь к входному файлу.');
  console.log('Пример: node convert.js input.svg output.png');
  process.exit(1);
}

// Если имя выходного файла не передано, подставим .png вместо .svg автоматически
const finalOutputPath = outputPath || inputPath.replace(/\.svg$/i, '.png');

convertSvgToPng(inputPath, finalOutputPath)
  .catch(err => console.error('Ошибка конвертации:', err));