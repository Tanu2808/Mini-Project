package com.careerguide.repository;

import com.careerguide.entity.Recommendation;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface RecommendationRepository extends JpaRepository<Recommendation, Long> {
    List<Recommendation> findByUserIdOrderByFinalScoreAsc(String userId);
    void deleteByUserId(String userId);
}
