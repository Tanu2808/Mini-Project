package com.careerguide.repository;

import com.careerguide.entity.UserInteraction;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface UserInteractionRepository extends JpaRepository<UserInteraction, Long> {

    /** All interactions for a given user, newest first. */
    List<UserInteraction> findByUserIdOrderByTimestampDesc(String userId);

    /** All interactions of a specific type for a user. */
    List<UserInteraction> findByUserIdAndInteractionType(
            String userId,
            UserInteraction.InteractionType interactionType
    );

    /** Check whether a user has already interacted with a specific job. */
    boolean existsByUserIdAndJobId(String userId, String jobId);

    /** All interactions for a specific job (used for aggregate CF signals). */
    List<UserInteraction> findByJobId(String jobId);
}
