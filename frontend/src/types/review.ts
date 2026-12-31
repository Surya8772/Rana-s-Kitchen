export type Review = {
  id: number;
  customer_name: string;
  rating: number;
  comment: string;
  created_at: string;
};

export type ReviewsResponse = {
  summary: {
    average: number;
    count: number;
  };
  reviews: Review[];
};
