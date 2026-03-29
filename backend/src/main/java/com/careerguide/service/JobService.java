package com.careerguide.service;

import com.careerguide.entity.Job;
import com.careerguide.repository.JobRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class JobService {

    private final JobRepository jobRepository;

    public List<Job> getAllJobs(String domain) {
        if (domain != null && !domain.isBlank()) {
            return jobRepository.findByDomainIgnoreCase(domain);
        }
        return jobRepository.findAll();
    }

    public Job getJobById(String id) {
        return jobRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Job not found: " + id));
    }
}
