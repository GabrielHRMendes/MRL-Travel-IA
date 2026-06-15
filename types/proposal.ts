export type VisualProposalTemplate = "classic" | "premium" | "compact";

export type IncludedItemKey =
  | "airfare"
  | "hosting"
  | "resort_all_inclusive"
  | "transfer"
  | "boarding_fees"
  | "carry_on"
  | "personal_item"
  | "breakfast"
  | "other";

export type IncludedItem = {
  key: IncludedItemKey;
  label: string;
  enabled: boolean;
};

export type VisualProposalFlight = {
  type: "IDA" | "VOLTA";
  airline?: string;
  date: string;
  origin: string;
  originCity?: string;
  originTime: string;
  destination: string;
  destinationCity?: string;
  destinationTime: string;
  stops: string;
  cabin?: string;
};

export type VisualProposalHotel = {
  name: string;
  room: string;
  mealPlan: string;
  nights?: string;
  eventDistanceLabel?: string;
};

export type VisualProposalPrice = {
  total: string;
  originalTotal?: string;
  promotionalTotal?: string;
  dePrice?: number | null;
  porPrice?: number | null;
  originalPrice?: number | null;
  promotionalPrice?: number | null;
  usedDiscountCoupon?: boolean;
  usedCouponDiscount?: boolean;
  couponCode?: string;
  hasDiscountCoupon?: boolean;
  promotionLabel?: string;
  installments?: string;
  cashLabel?: string;
  cardLabel?: string;
  payingPassengers?: number;
  nonPayingInfants?: number;
  pricePerPerson?: number | null;
  pricePerPersonLabel?: string;
  passengerBreakdownLabel?: string;
  perPersonWarning?: string;
};

export type VisualProposalData = {
  agencyName: string;
  title: string;
  destination: string;
  period: string;
  passengers: string;
  proposalTemplate?: VisualProposalTemplate;
  flights: VisualProposalFlight[];
  hotel?: VisualProposalHotel;
  includedItems: string[];
  price: VisualProposalPrice;
  notes?: string[];
};
