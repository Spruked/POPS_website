import { createContext, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

export interface Product {
  id: string;
  name: string;
  price: number;
  priceLabel: string;
  period: string;
  description: string;
  fulfillment: string;
  requiresReview?: boolean;
}

export interface CartItem extends Product {
  quantity: number;
}

interface CartContextValue {
  items: CartItem[];
  addItem: (product: Product) => void;
  removeItem: (id: string) => void;
  updateQuantity: (id: string, quantity: number) => void;
  clearCart: () => void;
  itemCount: number;
  subtotal: number;
  persistenceAvailable: boolean;
}

const CartContext = createContext<CartContextValue | undefined>(undefined);

export const PRODUCTS: Product[] = [
  {
    id: "guardian",
    name: "POPS Desktop Access",
    price: 99,
    priceLabel: "$99",
    period: "one-time Windows app license",
    description: "Published $99.00 one-time POPS Desktop for Windows license; lifetime POPS Membership included.",
    fulfillment: "Saved selection only. Checkout is disabled; no installer or license is delivered.",
  },
  {
    id: "guardian",
    name: "Guardian Beta Tester Access",
    price: 55,
    priceLabel: "$55",
    period: "beta tester one-time Windows app license",
    description: "Beta tester access to the full POPS desktop app with lifetime POPS Membership included.",
    fulfillment: "Windows installer and license activation instructions after checkout.",
  },
  {
    id: "opendoor",
    name: "Pay What You Can",
    price: 1,
    priceLabel: "Custom",
    period: "reviewed contribution",
    description: "Account-based Pay What You Can desktop access, with a contribution greater than zero; enrollment is not active yet.",
    fulfillment: "Not a cart product. The Open Door application and approval workflow are not active on this website.",
    requiresReview: true,
  },
  {
    id: "sponsor",
    name: "Sponsor a Father",
    price: 25,
    priceLabel: "$25+",
    period: "support contribution",
    description: "Contribute toward approved Windows Open Door access capacity.",
    fulfillment: "Saved selection only. Checkout and sponsorship fulfillment are unavailable; this is not a software license.",
  },
  {
    id: "membership",
    name: "POPS Membership",
    price: 12.99,
    priceLabel: "$12.99",
    period: "one-time lifetime membership",
    description: "Separate $12.99 one-time lifetime POPS Membership; not an application license.",
    fulfillment: "Saved selection only. Payment and community service availability remain to be confirmed.",
  },
];

export function getProduct(id: string) {
  return PRODUCTS.find((product) => product.id === id);
}

export function formatCurrency(amount: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(amount);
}

const CART_KEY = "pops:website-cart:v1";
function normalizeCart(value: unknown): CartItem[] {
  if (!Array.isArray(value)) return [];
  const result: CartItem[] = [];
  for (const entry of value) {
    if (!entry || typeof entry !== 'object') continue;
    const product = PRODUCTS.find(item => item.id === entry.id && !item.requiresReview);
    if (!product || result.some(item => item.id === product.id)) continue;
    const raw = Number(entry.quantity);
    if (!Number.isFinite(raw) || raw < 1) continue;
    const quantity = product.id === 'sponsor' ? Math.min(99, Math.floor(raw)) : 1;
    result.push({...product, quantity});
  }
  return result.some(item => item.id === 'guardian') ? result.filter(item => item.id !== 'membership') : result;
}
function readCart(): CartItem[] {
  try { const saved=JSON.parse(localStorage.getItem(CART_KEY) || '[]'); return normalizeCart(saved); }
  catch { return []; }
}
export function CartProvider({ children }: { children: ReactNode }) {
  const [items,setItems] = useState<CartItem[]>(readCart);
  const [persistenceAvailable,setPersistenceAvailable] = useState(true);
  useEffect(() => {
    try { localStorage.setItem(CART_KEY, JSON.stringify(items.map(({id,quantity})=>({id,quantity})))); setPersistenceAvailable(true); }
    catch { setPersistenceAvailable(false); }
  },[items]);
  useEffect(() => {
    const update=(event: StorageEvent)=> {if(event.key===CART_KEY || event.key===null)setItems(readCart());};
    window.addEventListener('storage',update);
    return ()=>window.removeEventListener('storage',update);
  },[]);
  const value=useMemo<CartContextValue>(()=>({
    items, persistenceAvailable,
    addItem: (product) => setItems(current=>{
      const canonical=getProduct(product.id);
      if(!canonical || canonical.requiresReview || (canonical.id==='membership' && current.some(item=>item.id==='guardian')))return current;
      const existing=current.find(item=>item.id===canonical.id);
      return normalizeCart(existing ? current.map(item=>item.id===canonical.id ? {...item,quantity:item.quantity+1}:item):[...current,{...canonical,quantity:1}]);
    }),
    removeItem: (id)=>setItems(current=>current.filter(item=>item.id!==id)),
    updateQuantity: (id,quantity)=>setItems(current=>normalizeCart(current.map(item=>item.id===id?{...item,quantity}:item))),
    clearCart: ()=>setItems([]),
    itemCount: items.reduce((total,item)=>total+item.quantity,0),
    subtotal: items.reduce((total,item)=>total+Math.round(item.price*100)*item.quantity,0)/100,
  }),[items,persistenceAvailable]);
  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}

export function useCart() {
  const context = useContext(CartContext);

  if (!context) {
    throw new Error("useCart must be used within CartProvider");
  }

  return context;
}
