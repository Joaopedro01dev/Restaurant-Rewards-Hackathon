const foodImages = import.meta.glob('../../comidas/*', {
  eager: true,
  import: 'default',
})

function normalizeKey(value) {
  return String(value || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]/g, '')
}

const normalizedImageMap = Object.fromEntries(
  Object.entries(foodImages).map(([path, src]) => {
    const filename = path.split('/').pop()?.split('.')[0] || ''
    return [normalizeKey(filename), src]
  }),
)

const directDishImageMap = {
  acaibowl: 'banoffee',
  bolognesepasta: 'macarraobolonhesa',
  burgercombolarge: 'comboburguergrande',
  carbonarapasta: 'carbonara',
  chickenburger: 'chickenburger',
  doublebaconburger: 'doublebaconbuguer',
  fishmoqueca: 'moquecadepeixe',
  fourcheesepizza: 'pizza4queijos',
  fries: 'batatafrita',
  grilledchickenplate: 'frangogrelhado',
  mushroomravioli: 'raviolidecogumelos',
  pokesalmon: 'poke',
  quinoasalad: 'saladadequinoa',
  smashburger: 'smashburger',
  sushicombo: 'combosushi',
  sushipremiumcombo: 'combosushi',
  tunasalad: 'saladadeatum',
}

const categoryFallbackImageMap = {
  brazilian: 'comidabrasileira',
  burger: 'smashburger',
  combo: 'comboburguergrande',
  dessert: 'brownie',
  drink: '',
  japanese: 'combosushi',
  pasta: 'carbonara',
  pizza: 'pizza4queijos',
  salad: 'saladadequinoa',
  side: 'batatafrita',
}

function getImageByKey(key) {
  if (!key) {
    return ''
  }

  return normalizedImageMap[normalizeKey(key)] || ''
}

export function getDishImage(dish) {
  const normalizedName = normalizeKey(dish?.name)
  const directImage = getImageByKey(directDishImageMap[normalizedName] || normalizedName)

  if (directImage) {
    return directImage
  }

  return getImageByKey(categoryFallbackImageMap[(dish?.category_name || '').toLowerCase()])
}

export function getDishAlt(dish) {
  return `Imagem ilustrativa de ${dish?.name || 'prato'}`
}

export function withDishImage(dish) {
  return {
    ...dish,
    imageSrc: getDishImage(dish),
    imageAlt: getDishAlt(dish),
  }
}
