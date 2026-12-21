export type MenuItem = {
  id: number;
  slug: string;
  name: string;
  description: string;
  price_paise: number;
  is_available: boolean;
  spice_level: number;
  is_jain_friendly: boolean;
  image_is_placeholder: boolean;
  image_url: string | null;
};

export type MenuCategory = {
  id: number;
  slug: string;
  name: string;
  sort_order: number;
  items: MenuItem[];
};
