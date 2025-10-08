export interface MenuItem {
  id: string;
  label: string;
  icon?: string;
  route?: string;
  url?: string;
  children?: MenuItem[];
  permissions?: string[];
  order: number;
  active?: boolean;
}

export interface MenuConfig {
  items: MenuItem[];
}