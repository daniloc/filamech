export const zipName = (format: string) => (format === '3mf' ? 'colors-3mf.zip' : 'colors.zip')

// Shared by the editor, build guide and by-color downloads.
export const frameMaterials = [
  ['PLA for display', 'It gives the best finish, but joints can lose holding strength over time.'],
  ['PETG for heavy play', 'The finish can look plainer, but joints grip better through repeated posing.'],
]
export const filamentTip =
  'PLA and PETG both work well for armor. Try PETG for translucent parts. Pick a color for each part in Customize.'

export function printGuide(includeFrame: boolean, format: string) {
  return [
    ...(includeFrame
      ? ['Skeleton material', ...frameMaterials.map(([title, body]) => title + '. ' + body)]
      : []),
    '',
    'Armor',
    filamentTip,
    '',
    'Keep the supplied orientation and 100% scale. Leave slicer supports and extra brims off.',
    ...(format === '3mf'
      ? ['Open each plate as a project in Bambu Studio. Keep the supplied settings for each part.']
      : [
          'Use a 0.4 mm nozzle, 0.20 mm layers, 6 walls, 15% gyroid infill, Arachne and random seams.',
          'Use 25 mm/s for the first layer and bridges and 50 mm/s for outer walls.',
        ]),
    'Check the first layer, bridges and built-in breakaways in the sliced preview before printing.',
  ].join('\n')
}

export const armGuide: Record<string, string[]> = {
  maintenance: [
    'Print the wrench standing on both jaw tips, with the post pointing up.',
    'Press the shoulder plates into the upper arms. Slide both white gauntlets onto the forearms from the wrist.',
    'Left · Push the fist into the wrist.',
    'Right · Align the wrench tabs with the wrist slots. Press in and turn 90° to lock.',
  ],
  prism: [
    'Print the accelerator and its separate plug face down, with the lock post pointing up.',
    'Press the shoulder plates into the upper arms. On the right, slide on the gauntlet and press in the fist.',
    'Left · Slide the octagonal collar on first, opening toward the elbow bend. Follow with the narrow navy ring, copper ring and second navy ring.',
    'Press the navy plug into the copper accelerator, grooved face out. Align the tabs with the wrist slots, press in and turn 90° to lock.',
  ],
  breakwater: [
    'Print the wrench on both jaw tips, the flared collar wide end down and the bell plug grooved face down. Keep the supplied orientation.',
    'Press the shoulder plates into the upper arms. Slide each stack onto its core from the wrist, tall collar first. Face the opening toward the elbow bend.',
    'Left · Cannon — Orange flared collar, 9 mm black ring, then the octagonal teal cannon. Press the narrow end of the aqua plug into the bell until the grooved face sits flush.',
    'Right · Wrench — Cream octagonal collar, 2 mm black ring, 4 mm cream hex ring, 2.5 mm aqua ring, then the black wrench.',
    'Line up each cap’s tabs with the wrist slots. Push in and turn 90° to lock. Check both elbows move freely.',
  ],
}
