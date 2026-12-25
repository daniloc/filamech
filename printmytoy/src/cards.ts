import { maxPreviewCode } from './links.ts'
export const kits = ['Maintenance', 'Prism', 'Breakwater']
export type CardPage = 'home' | 'guide' | 'edit'
export function card(page: CardPage, id: string | null) {
  const kit = kits.find((name) => name.toLowerCase() === id)
  if (!kit && page === 'home')
    return {
      key: 'filamech',
      path: '/',
      title: 'Filamech Armor System · printmytoy.app',
      description:
        'Pose a robot, customize its armor and print your own. Free 3MF kits optimized for Bambu Studio and STL kits with illustrated assembly guides.',
      alt: 'The Filamech lineup with Maintenance, Prism and Breakwater on a folded assembly sheet.',
    }
  const name = kit ?? kits[0]
  const robot = name.toLowerCase()
  const suffix = '?robot=' + robot
  if (page === 'guide')
    return {
      key: robot + '-guide',
      path: '/print' + suffix,
      title: name + ' build guide · Filamech',
      description:
        'Build ' +
        name +
        ' from the skeleton out. Follow the illustrated steps for support removal, joint assembly and armor.',
      alt: name + ' assembly guide with a technical drawing of the armor and its wrist tool.',
    }
  if (page === 'edit')
    return {
      key: robot + '-editor',
      path: '/customize' + suffix,
      title: 'Customize ' + name + ' · Filamech',
      description:
        'Open an editable robot based on ' +
        name +
        '. Change the shapes, tools and filament colors, then export your own print kit.',
      alt: 'Exploded view of the ' + name + ' base kit in the Filamech armor editor.',
    }
  return {
    key: robot,
    path: '/' + suffix,
    title: name + ' · Filamech Armor System',
    description:
      'Pose, customize and 3D print ' +
      name +
      '. Get the skeleton, armor and tools as a 3MF optimized for Bambu Studio or as STL, with illustrated instructions.',
    alt: name + ' in its printed colors against a folded Filamech assembly sheet.',
  }
}
export const cardPath = (key: string) => '/cards/' + key + '.jpg'
export const previewPath = '/cards/design.jpg'
export function previewCode(url: URL) {
  const value = url.searchParams.get('design')
  return value && value.length <= maxPreviewCode && /^PMT1\.[A-Za-z0-9_-]+$/.test(value) ? value : null
}
export function cardForUrl(url: URL) {
  const page = url.pathname === '/print' ? 'guide' : url.pathname === '/customize' ? 'edit' : 'home'
  const base = card(page, url.searchParams.get('robot'))
  const code = page === 'edit' && previewCode(url)
  if (!code) return { ...base, image: cardPath(base.key) }
  return {
    ...base,
    path: base.path + '&design=' + code,
    image: previewPath + '?design=' + code,
    title: 'Custom Filamech robot · Armor editor',
    description:
      'Open a copy of this robot. Pose it, change the armor and colors, or download the print kit.',
    alt: 'The shared Filamech robot in its custom armor and colors.',
  }
}
